#!/usr/bin/env python3
"""Re-render recorded CADRE stack states using Isaac Sim's RTX renderer.

Run with Isaac Sim 5.1's python.sh, not the homepage's Python interpreter.
Robot, table and block USDs are external NVIDIA assets; they are not vendored.
"""
import argparse
import hashlib
import json
from pathlib import Path

parser = argparse.ArgumentParser(__doc__)
parser.add_argument('--robot-usd', type=Path, required=True)
parser.add_argument('--props-root', type=Path, required=True)
parser.add_argument('--reference', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
parser.add_argument('--indices', type=int, nargs='+', default=[0, 1])
parser.add_argument('--size', type=int, default=1400)
args = parser.parse_args()
args.output.mkdir(parents=True, exist_ok=True)

from isaacsim import SimulationApp

app = SimulationApp({'headless': True, 'renderer': 'PathTracing',
                     'width': args.size, 'height': args.size,
                     'samples_per_pixel_per_frame': 32,
                     'max_bounces': 8, 'denoiser': True,
                     'sync_loads': True, 'multi_gpu': False})

import carb
import numpy as np
import omni.replicator.core as rep
import omni.usd
from PIL import Image
from pxr import Gf, UsdGeom, UsdLux
from isaacsim.core.api import World
from isaacsim.core.api.robots import Robot
from isaacsim.core.prims import SingleXFormPrim
from isaacsim.core.utils.stage import add_reference_to_stage, is_stage_loading
from isaacsim.core.utils.types import ArticulationAction

settings = carb.settings.get_settings()
settings.set('/rtx/pathtracing/spp', 32)
settings.set('/rtx/pathtracing/totalSpp', 256)
settings.set('/rtx/pathtracing/maxBounces', 8)
settings.set('/rtx/pathtracing/optixDenoiser/enabled', True)
settings.set('/rtx/post/tonemap/op', 6)
settings.set('/rtx/post/histogram/enabled', False)
rep.orchestrator.set_capture_on_play(False)

world = World(stage_units_in_meters=1.0)
stage = omni.usd.get_context().get_stage()
UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.z)
add_reference_to_stage(str(args.robot_usd.resolve()), '/World/Franka')
robot = world.scene.add(Robot(prim_path='/World/Franka', name='franka'))
table_path = args.props_root / 'Mounts/SeattleLabTable/table_instanceable.usd'
add_reference_to_stage(str(table_path.resolve()), '/World/Table')
table = SingleXFormPrim('/World/Table')
table.set_world_pose(np.array([0.5, 0., 0.]), np.array([.70710678, 0., 0., .70710678]))
blocks = {}
for name, color in [('cube_1', 'blue'), ('cube_2', 'red')]:
    add_reference_to_stage(str((args.props_root / f'Blocks/{color}_block.usd').resolve()), '/World/' + name)
    blocks[name] = SingleXFormPrim('/World/' + name)

dome = UsdLux.DomeLight.Define(stage, '/World/StudioDome')
dome.CreateIntensityAttr(650.)
dome.CreateColorAttr(Gf.Vec3f(1., 1., 1.))
key = UsdLux.RectLight.Define(stage, '/World/Key')
key.CreateIntensityAttr(1800.)
key.CreateWidthAttr(2.)
key.CreateHeightAttr(2.)
UsdGeom.Xformable(key).AddTranslateOp().Set(Gf.Vec3d(.5, -.7, 2.5))
fill = UsdLux.RectLight.Define(stage, '/World/Fill')
fill.CreateIntensityAttr(1100.)
fill.CreateWidthAttr(2.)
fill.CreateHeightAttr(2.)
fill_transform = Gf.Matrix4d().SetLookAt(Gf.Vec3d(1.5, -2., 1.8),
                                       Gf.Vec3d(.35, 0., .3), Gf.Vec3d(0., 0., 1.)).GetInverse()
UsdGeom.Xformable(fill).AddTransformOp().Set(fill_transform)
camera = rep.create.camera(position=(1.45, -1.75, 1.13), look_at=(.26, 0., .31),
                           focal_length=47., clipping_range=(.01, 100.), name='CADRECamera')
product = rep.create.render_product(camera, (args.size, args.size))
rgb = rep.AnnotatorRegistry.get_annotator('rgb')
rgb.attach(product)
for _ in range(20):
    app.update()
while is_stage_loading():
    app.update()
world.reset()
print('ROBOT_DOFS', robot.dof_names, flush=True)
ref = np.load(args.reference)
metadata = {'renderer': 'Isaac Sim 5.1.0 RTX PathTracing',
            'render_mode': settings.get('/rtx/rendermode'),
            'tonemap': 'ACES', 'samples_per_pixel_per_frame': 32, 'total_spp': 256,
            'reference': str(args.reference),
            'reference_sha256': hashlib.sha256(args.reference.read_bytes()).hexdigest(),
            'robot_usd': str(args.robot_usd), 'table_usd': str(table_path),
            'camera': {'position': [1.45, -1.75, 1.13], 'look_at': [.26, 0., .31], 'focal_length': 47.},
            'resolution': [args.size, args.size], 'frames': []}
for i in args.indices:
    # Replicator pauses the timeline after capture. Resume before writing the
    # next state so PhysX flushes the new articulation transforms to USD.
    world.play()
    q = np.r_[ref['state_arm_q'][i], ref['state_finger_q'][i]]
    robot.set_joint_positions(q)
    robot.set_joint_velocities(np.zeros_like(q))
    robot.get_articulation_controller().apply_action(ArticulationAction(joint_positions=q))
    for name, block in blocks.items():
        p = ref[f'state_{name}_position'][i]
        rot = Gf.Matrix3d(*ref[f'state_{name}_rotation'][i].reshape(-1).tolist()).GetTranspose()
        quat = rot.ExtractRotation().GetQuat()
        block.set_world_pose(p, np.r_[quat.GetReal(), quat.GetImaginary()])
    world.step(render=True)
    hand = stage.GetPrimAtPath('/World/Franka/panda_hand')
    matrix = UsdGeom.XformCache().GetLocalToWorldTransform(hand)
    grip = np.array(matrix.Transform(Gf.Vec3d(0., 0., .1034)))
    pose_error = float(np.linalg.norm(grip - ref['state_ee_position'][i]))
    if pose_error > .01:
        raise ValueError(f'Restored gripper differs from reference by {pose_error:.6f} m')
    for _ in range(8):
        rep.orchestrator.step(rt_subframes=16, delta_time=0., pause_timeline=True)
    pixels = rgb.get_data()
    source_index = int(ref['source_index'][i]) if 'source_index' in ref else i
    filename = f'frame_{source_index:04d}.png'
    Image.fromarray(pixels[:, :, :3]).save(args.output / filename)
    row = {'index': source_index, 'episode': int(ref['episode'][i]), 'step': int(ref['step'][i]),
           'image': filename, 'arm_q': q[:7].tolist(), 'finger_q': q[7:].tolist(),
           'cube_1_position': ref['state_cube_1_position'][i].tolist(),
           'cube_2_position': ref['state_cube_2_position'][i].tolist(),
           'cube_1_rotation': ref['state_cube_1_rotation'][i].tolist(),
           'cube_2_rotation': ref['state_cube_2_rotation'][i].tolist(),
           'rendered_joint_positions': robot.get_joint_positions().tolist(),
           'rendered_gripper_position': grip.tolist(),
           'gripper_position_error_m': pose_error}
    metadata['frames'].append(row)
    print('SAVED', filename, flush=True)
(args.output / 'render.json').write_text(json.dumps(metadata, indent=2) + '\n')
stage.GetRootLayer().Export(str(args.output / 'scene.usda'))
app.close()
