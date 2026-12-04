#!/usr/bin/env python3
"""Replace only the robots in the original CADRE image with Isaac RGBA layers.

Requires NumPy, OpenCV and Pillow. Retains the source's original pixels outside
the old/new robot silhouettes, and explicitly protects every diagram element.
"""
import argparse
import hashlib
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

parser = argparse.ArgumentParser(__doc__)
parser.add_argument('--source', type=Path, required=True)
parser.add_argument('--left', type=Path, required=True)
parser.add_argument('--right', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
parser.add_argument('--evidence', type=Path, required=True)
args = parser.parse_args()
args.evidence.mkdir(parents=True, exist_ok=True)
original = np.array(Image.open(args.source).convert('RGB'))
H, W = original.shape[:2]
assert (W, H) == (1672, 941)

protected = np.zeros((H,W), np.uint8)
regions = {
    'headings': (0,0,W,125),
    'central_diagram': (632,125,998,650),
    'milestones_and_caption': (0,650,W,H),
    'left_tray': (373,536,630,643),
    'right_tray': (1295,536,1575,643),
}
for x0,y0,x1,y1 in regions.values():
    protected[y0:y1,x0:x1] = 255
for center, radius in [((580,205),65), ((1550,205),68)]:
    cv2.circle(protected,center,radius,255,-1)
red_cube = np.zeros((H,W), np.uint8)
r = original[445:509,480:540].astype(np.int16)
red_cube[445:509,480:540] = ((r[:,:,0]>100)&(r[:,:,0]-r[:,:,1]>15)&(r[:,:,0]-r[:,:,2]>15))*255
red_cube = cv2.dilate(red_cube,np.ones((3,3),np.uint8))
protected |= red_cube

body = np.zeros((H,W),np.uint8)
base = np.zeros_like(body)
for dx in [0,918]:
    crop = original[125:568,88+dx:582+dx].astype(np.int16)
    gray = (crop.max(2)-crop.min(2)<45)&(crop.min(2)<250)
    local = gray.astype(np.uint8)*255
    local = cv2.morphologyEx(local,cv2.MORPH_CLOSE,np.ones((3,3),np.uint8))
    contours,_ = cv2.findContours(local,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
    local[:] = 0
    for contour in contours:
        if cv2.contourArea(contour)>100:
            cv2.drawContours(local,[contour],-1,255,-1)
    body[125:568,88+dx:582+dx] = cv2.dilate(local,np.ones((5,5),np.uint8))
    polygon = np.array([(108,565),(238,565),(240,575),(262,580),
                        (264,628),(258,639),(102,639),(99,622),(100,585)])
    polygon[:,0] += dx
    cv2.fillPoly(base,[polygon],255)
    cv2.ellipse(base,(196+dx,621),(125,30),0,0,360,255,-1)
body[565:] = 0
body[protected>0] = 0
base[protected>0] = 0
base_distance = cv2.distanceTransform(base,cv2.DIST_L2,5)
clean = original.copy()

# Recover the small white-background areas previously hidden by the old arms.
# Samples come from the untouched white margin of this same source image.
yy, xx = np.nonzero(body)
clean[yy,xx] = original[yy,10+(xx%60)]

# Only the original base footprint needs reconstruction on the existing gray
# platform. Fit its unoccluded, adjacent surface on each scanline; no platform
# pixels outside the removed base and its contact shadow are changed.
for dx in [0,918]:
    sy, sx = np.mgrid[575:648,60+dx:373+dx]
    colors = original[sy,sx].astype(float)
    valid = (base[sy,sx]==0)&(colors.min(2)>170)&(colors.max(2)<239)
    valid &= colors.max(2)-colors.min(2)<35
    def design(x,y):
        x=(x-dx-210)/160
        y=(y-610)/45
        return np.column_stack([np.ones(x.size),x.ravel(),y.ravel(),
                                (x*x).ravel(),(x*y).ravel(),(y*y).ravel()])
    A = design(sx[valid],sy[valid])
    values = colors[valid]
    keep = np.ones(len(values),bool)
    for _ in range(4):
        coefficients = np.linalg.lstsq(A[keep],values[keep],rcond=None)[0]
        errors = np.linalg.norm(values-A@coefficients,axis=1)
        keep = errors < max(5.,float(np.median(errors))*3.)
    for y in range(565,650):
        target = np.flatnonzero(base[y] & (np.arange(W)>=70+dx) & (np.arange(W)<290+dx))
        if len(target):
            fitted = design(target,np.full(target.shape,y))@coefficients
            adjacent = np.median(original[y,280+dx:330+dx],axis=0)
            blend = np.clip((y-568)/7,0,1)
            fill = np.clip(fitted*blend+adjacent*(1-blend),0,255)
            distance = base_distance[y,target]
            weight = np.clip(distance/9,0,1)[:,None]
            if 578 <= y <= 638:
                weight[(target>=100+dx)&(target<=264+dx)] = 1
            clean[y,target] = np.rint(fill*weight+original[y,target]*(1-weight)).astype(np.uint8)
    # A small contact shadow belongs to the replaced base footprint only.
    shadow = np.zeros((H,W),np.uint8)
    cv2.ellipse(shadow,(158+dx,628),(74,7),0,0,360,32,-1)
    shadow = cv2.GaussianBlur(shadow,(0,0),3.).astype(float)/255
    shadow[base==0] = 0
    clean = np.rint(clean.astype(float)*(1-shadow[:,:,None])).astype(np.uint8)

canvas = Image.fromarray(clean).convert('RGBA')
new_mask = np.zeros((H,W),np.uint8)
for path, dx in [(args.left,0),(args.right,918)]:
    layer = Image.open(path).convert('RGBA')
    assert layer.size == (W,H)
    shifted = Image.new('RGBA',(W,H),(0,0,0,0))
    shifted.paste(layer,(dx,0))
    alpha = np.array(shifted.getchannel('A'))
    alpha[protected>0] = 0
    shifted.putalpha(Image.fromarray(alpha))
    new_mask |= (alpha>0).astype(np.uint8)*255
    canvas.alpha_composite(shifted)
result = np.array(canvas.convert('RGB'))
result[protected>0] = original[protected>0]
changed = np.any(result != original,axis=2)
allowed = (body>0)|(base>0)|(new_mask>0)
assert not np.any(changed & ~allowed), 'A pixel outside the robot regions changed'
assert not np.any(changed & (protected>0)), 'A protected diagram pixel changed'
checks = {}
for name,(x0,y0,x1,y1) in regions.items():
    checks[name] = int(changed[y0:y1,x0:x1].sum())
assert all(value==0 for value in checks.values())
args.output.parent.mkdir(parents=True,exist_ok=True)
Image.fromarray(result).save(args.output,optimize=True)
Image.fromarray(changed.astype(np.uint8)*255).save(args.evidence/'changed-pixels.png')
Image.fromarray(allowed.astype(np.uint8)*255).save(args.evidence/'robot-region.png')
metadata = {
    'source': str(args.source),
    'source_sha256': hashlib.sha256(args.source.read_bytes()).hexdigest(),
    'left_layer_sha256': hashlib.sha256(args.left.read_bytes()).hexdigest(),
    'right_layer_sha256': hashlib.sha256(args.right.read_bytes()).hexdigest(),
    'output_sha256': hashlib.sha256(args.output.read_bytes()).hexdigest(),
    'protected_region_changed_pixels': checks,
    'changed_pixels_outside_robot_region': int((changed & ~allowed).sum()),
    'changed_pixels': int(changed.sum()),
    'right_layer_offset_pixels': [918,0],
}
(args.evidence/'composite.json').write_text(json.dumps(metadata,indent=2)+'\n')
print(json.dumps(metadata,indent=2))
