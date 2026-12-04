#!/usr/bin/env python3
"""Render isolated, articulated Franka USD layers for the original CADRE diagram.

Run with Isaac Sim 5.1 python.sh. This is static USD articulation posing and RTX
rendering, not a policy rollout. No image generation or robot repainting is used.
"""
import argparse
import json
from pathlib import Path

parser = argparse.ArgumentParser(__doc__)
parser.add_argument('--robot-usd', type=Path, required=True)
parser.add_argument('--pose', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
parser.add_argument('--variants', type=Path, nargs='*', default=[])
args = parser.parse_args()
args.output.mkdir(parents=True, exist_ok=True)
pose = json.loads(args.pose.read_text())

from isaacsim import SimulationApp
app = SimulationApp({'headless': True, 'renderer': 'PathTracing',
                     'width': 1672, 'height': 941, 'multi_gpu': False,
                     'samples_per_pixel_per_frame': 32, 'max_bounces': 8,
                     'denoiser': True, 'sync_loads': True})

import carb
import numpy as np
import omni.replicator.core as rep
import omni.usd
from PIL import Image
from pxr import Gf, UsdGeom, UsdLux, UsdPhysics
from isaacsim.core.utils.stage import add_reference_to_stage, is_stage_loading

settings = carb.settings.get_settings()
settings.set('/rtx/pathtracing/spp', 32)
settings.set('/rtx/pathtracing/totalSpp', 256)
settings.set('/rtx/pathtracing/maxBounces', 8)
settings.set('/rtx/pathtracing/optixDenoiser/enabled', True)
settings.set('/rtx/post/tonemap/op', 6)
settings.set('/rtx/post/backgroundZeroAlpha/enabled', True)
settings.set('/rtx/post/backgroundZeroAlpha/outputAlphaInComposite', True)
settings.set('/rtx/post/backgroundZeroAlpha/premultiplyColorByAlpha', False)
settings.set('/rtx/post/backgroundZeroAlpha/backgroundDefaultColor', (1., 1., 1.))
rep.orchestrator.set_capture_on_play(False)
stage = omni.usd.get_context().get_stage()
UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.z)
add_reference_to_stage(str(args.robot_usd.resolve()), '/World/Franka')

def rotation(axis, angle):
    c, s = np.cos(angle), np.sin(angle)
    if axis == 'x':
        return np.array([[1,0,0],[0,c,-s],[0,s,c]])
    if axis == 'z':
        return np.array([[c,-s,0],[s,c,0],[0,0,1]])

def frames(q, aperture):
    # Franka Panda's published URDF origins. Checked against the task's
    # recorded end-effector poses to within two micrometres.
    pi = np.pi
    origins = [([0,0,.333],0), ([0,0,0],-pi/2),
               ([0,-.316,0],pi/2), ([.0825,0,0],pi/2),
               ([-.0825,.384,0],-pi/2), ([0,0,0],pi/2),
               ([.088,0,0],pi/2)]
    t = np.eye(4)
    result = {'panda_link0': t.copy()}
    for i, (angle, (offset, rx)) in enumerate(zip(q, origins), 1):
        local = np.eye(4)
        local[:3,3] = offset
        local[:3,:3] = rotation('x', rx) @ rotation('z', angle)
        t = t @ local
        result[f'panda_link{i}'] = t.copy()
    local = np.eye(4)
    local[:3,3] = [0,0,.107]
    local[:3,:3] = rotation('z', -pi/4)
    hand = t @ local
    result['panda_hand'] = hand
    for name, sign in [('panda_leftfinger', 1), ('panda_rightfinger', -1)]:
        local = np.eye(4)
        local[:3,3] = [0, sign*aperture, .0584]
        result[name] = hand @ local
    return result

def set_frames(aperture, current_pose=None):
    current_pose = current_pose or pose
    for name, transform in frames(current_pose['joint_positions'], aperture).items():
        prim = stage.GetPrimAtPath('/World/Franka/' + name)
        if prim.HasAPI(UsdPhysics.RigidBodyAPI):
            UsdPhysics.RigidBodyAPI(prim).CreateRigidBodyEnabledAttr(False)
        xf = UsdGeom.Xformable(prim)
        xf.ClearXformOpOrder()
        xf.AddTransformOp().Set(Gf.Matrix4d(*transform.T.reshape(-1).tolist()))

set_frames(.038)
dome = UsdLux.DomeLight.Define(stage, '/World/Dome')
dome.CreateIntensityAttr(650.)
dome.CreateColorAttr(Gf.Vec3f(1.))
for name, eye, intensity, size in [
        ('Key', (1.,-3.,3.), 2200., 2.),
        ('Fill', (-2.,-1.,2.), 1000., 2.)]:
    light = UsdLux.RectLight.Define(stage, '/World/' + name)
    light.CreateIntensityAttr(intensity)
    light.CreateWidthAttr(size)
    light.CreateHeightAttr(size)
    matrix = Gf.Matrix4d().SetLookAt(Gf.Vec3d(*eye), Gf.Vec3d(.2,0,.4),
                                    Gf.Vec3d(0,0,1)).GetInverse()
    UsdGeom.Xformable(light).AddTransformOp().Set(matrix)

W, H = 1672, 941
scale = pose['scale']
anchor = pose['anchor']
right, up, out = [np.array(pose['camera_' + key]) for key in ['right', 'up', 'out']]
target = right*((W/2-anchor[0])/scale) + up*((anchor[1]-H/2)/scale)
eye = target + out*4.
camera = UsdGeom.Camera.Define(stage, '/World/Camera')
camera.CreateProjectionAttr(UsdGeom.Tokens.orthographic)
camera.CreateHorizontalApertureAttr(W/scale*10)
camera.CreateVerticalApertureAttr(H/scale*10)
camera.CreateClippingRangeAttr(Gf.Vec2f(.01, 100.))
matrix = Gf.Matrix4d().SetLookAt(Gf.Vec3d(*eye), Gf.Vec3d(*target),
                                Gf.Vec3d(0,0,1)).GetInverse()
UsdGeom.Xformable(camera).AddTransformOp().Set(matrix)
product = rep.create.render_product('/World/Camera', (W*2,H*2))
rgb = rep.AnnotatorRegistry.get_annotator('rgb')
depth = rep.AnnotatorRegistry.get_annotator('distance_to_camera')
rgb.attach(product)
depth.attach(product)
for _ in range(12):
    app.update()
while is_stage_loading():
    app.update()
metadata = {'renderer': 'Isaac Sim 5.1.0 RTX PathTracing', 'pose': pose,
            'camera_eye': eye.tolist(), 'camera_target': target.tolist(),
            'robot_usd': str(args.robot_usd), 'layers': []}
variants = [pose] + [json.loads(path.read_text()) for path in args.variants]
for variant, current_pose in enumerate(variants):
    for side, aperture in [('left', .038), ('right', .04)]:
        name = side if len(variants) == 1 else f'variant{variant}_{side}'
        set_frames(aperture, current_pose)
        for _ in range(4):
            rep.orchestrator.step(rt_subframes=16, delta_time=0., pause_timeline=True)
        rgba = rgb.get_data().copy()
        distances = depth.get_data()
        mask = np.isfinite(distances) & (distances > 0.) & (distances < 10.)
        rgba = np.dstack([rgba[:,:,:3], np.where(mask,255,0).astype(np.uint8)])
        layer = Image.fromarray(rgba).resize((W,H), Image.Resampling.LANCZOS)
        layer.save(args.output / (name + '.png'))
        metadata['layers'].append({'name': name, 'finger_position': aperture,
                                   'joint_positions': current_pose['joint_positions'],
                                   'alpha_range': [int(rgba[:,:,3].min()), int(rgba[:,:,3].max())]})
        print('SAVED', name, metadata['layers'][-1], flush=True)
(args.output / 'render.json').write_text(json.dumps(metadata, indent=2) + '\n')
stage.GetRootLayer().Export(str(args.output / 'scene.usda'))
app.close()
