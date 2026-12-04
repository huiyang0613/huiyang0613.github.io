# Editing this homepage

The homepage is a static page generated from JSON content and an HTML template. Edit the sources, then run `python3 scripts/build.py`. Direct changes to the root `index.html` are overwritten on the next build.

## Profile and sections

`_data/profile.json` contains the name, email, biography, social profiles, experience, and miscellaneous information.

- Biography paragraphs support inline HTML for links and emphasis.
- Social links use the icon names defined in `assets/icons.svg`. Only the supplied Google Scholar, Email, and GitHub links are included. Google Scholar uses `hl=en` to open the English interface while retaining the same profile ID.
- Experience entries contain the institution, dates, location, optional detail, advisor, and local logo path. They include the NUS visit and Hunan University Ph.D. studies (Sep 2022–Present), advised by Wei Sun. The red Hunan University emblem in `files/Logos/HNU_logo.svg` is converted from the first artboard of the official `校徽.ai` vector file in the [university's logo download package](https://100.hnu.edu.cn/xiaohuixiaoming.zip), linked from its [identity download page](https://100.hnu.edu.cn/bsxz1/bsxz.htm). It contains native vector paths, uses the official standard red `#9d1d22`, and has a transparent background with a tightly fitted square viewBox.
- The current Misc. section contains academic service. Optional `interests` and `other` values can be filled in later to add a Beyond research column; empty values do not display placeholders.
- The portrait was copied from the supplied `profile.jpg` without changing the image. Keep its width and height attributes in `templates/index.html` consistent when replacing it with a differently sized photo.

## Publications

Each publication has a separate JSON file in `_publications/`. The catalog contains 13 records, including the existing GenHOI and HOMAE entries. The earlier SinRef-6D preprint is omitted in favor of its T-RO article. **Show selected** is the default view, both in the generated HTML and after JavaScript initialization. Unselected papers and empty year groups start hidden to prevent an initial flash of the full list.

Required fields are `title`, `venue`, `selected`, `authors`, `media`, and `links`. Optional fields are `summary` and `highlight`.

- Filenames use `YYYY_MM_...json`. They determine the descending display order and year heading; there is no separate publication `date` field.
- `selected` must be the JSON boolean `true` or `false`. The selected papers are CADRE, GenHOI, HOMAE, LanCOPE, DA-Pose (depth recovery and adaptive refinement), and Diff9D (TPAMI). The IJCV survey and SinRef-6D (T-RO) are only shown under **Show all**, which displays every record.
- Prefix a filename with `_` to hide a record in both views while retaining its source.
- The profile owner's name is bolded in author lists automatically. An author name ending in `*` adds the Equal contribution note.
- Each author may have a boolean `corresponding` field. A true value adds a superscript `†` and a Corresponding author legend. These flags are explicit metadata, not inferred by the renderer from author order. Per the owner's instructions, Hui Yang is marked on the 7 papers where Hui Yang is not first author; first-author papers have no corresponding-author marker.
- Image media uses `{"type": "image", "src": "files/Project/teaser.png"}`. An optional `hover_src` enables switching by mouse hover, touch, or keyboard.
- Prefer landscape main/framework figures. Desktop and mobile previews use a 16:9 area with `object-fit: contain`, preserving every figure's proportions and complete content. The survey uses its taxonomy overview; the visual-tactile paper retains a text cover until its figure is available.
- Video media uses `type: "video"` with `src` and `poster`. Videos play muted and looping without visible controls, pause off screen, and resume when visible.
- Links point directly to papers, project sites, or code. No internal publication detail pages are generated.

### Publication catalog sources

Metadata and links were checked on 2026-11-30 against publisher pages, author repositories, and arXiv records. Previews were updated to landscape main/framework figures on 2026-12-01 using the source figures listed below. Citation counts in the supplied list are not displayed because they change over time. Filenames use the publication's issue month where available, or its online/preprint month otherwise. Existing GenHOI and HOMAE metadata is unchanged.

| Record | Metadata source | Preview source |
| --- | --- | --- |
| CADRE (arXiv preprint) | Owner-provided `2026_11_arxiv_CADRE.json`, imported on 2026-12-04; [project page](https://huiyang0613.github.io/CADRE-page/), [arXiv](https://arxiv.org/abs/2612.05022), and [code](https://github.com/huiyang0613/CADRE) verified on 2026-12-05 | `files/CADRE/CADRE_isaac_preview.png`: actual Isaac Sim 5.1 RTX path-traced renders of the project's Stack Two Cubes task, using the official Isaac Lab Franka Panda, SeattleLabTable, and red/blue block USD assets. Robot joints and object poses are restored from the owner's recorded simulator states. Original RGB renders, selected states, hashes and capture metadata are in `files/CADRE/isaac/`; see the rendering instructions below. Previous AI illustrations and the paper method overview are retained but not displayed. |
| GenHOI (ECCV 2026) | Existing publication record | Provided standalone `ECCV2026/Fig2.pdf`: GenHOI framework |
| HOMAE (TMM 2026) | Existing publication record | [arXiv v2, Figure 2: HOMAE framework](https://arxiv.org/html/2506.10816v2#S3.F2), stored as `files/HOMAE/main-figure.png` (1885×780 landscape image) |
| Pose survey (IJCV 2026) | [Publisher](https://link.springer.com/article/10.1007/s11263-025-02646-6), [arXiv](https://arxiv.org/abs/2405.07801) | [Author repository: taxonomy.png](https://github.com/CNJianLiu/Awesome-Object-Pose-Estimation/blob/main/resources/taxonomy.png) |
| MH6D (TNNLS 2024, early access) | [Paper](https://ieeexplore.ieee.org/document/10433529), [author citation](https://github.com/CNJianLiu/MH6D#citation) | [Author repository: Fig0.jpg](https://github.com/CNJianLiu/MH6D/blob/main/image/Fig0.jpg), verified against local PDF p. 4, Figure 2: MH6D workflow |
| Diff9D (TPAMI 2025) | [Paper](https://ieeexplore.ieee.org/document/10930708), [arXiv](https://arxiv.org/abs/2502.02525) | [arXiv, Figure 3: Diff9D workflow](https://arxiv.org/html/2502.02525v1#S3.F3) |
| DGPF6D (TII 2024) | [Publisher](https://ieeexplore.ieee.org/document/10475688) | Provided local PDF, p. 5, Figure 6: two-stage contrastive learning framework |
| MonoDiff9D (ICRA 2025) | [arXiv acceptance note](https://arxiv.org/abs/2504.10433), [author citation](https://github.com/CNJianLiu/MonoDiff9D#citation) | [Author repository: Fig0.png](https://github.com/CNJianLiu/MonoDiff9D/blob/main/image/Fig0.png), identical to [arXiv Figure 2: MonoDiff9D workflow](https://arxiv.org/html/2504.10433v1#S3.F2) |
| Depth recovery (RA-L 2025) | [Publisher DOI](https://doi.org/10.1109/LRA.2025.3559841), [UWA record](https://research-repository.uwa.edu.au/en/publications/rgb-based-category-level-object-pose-estimation-via-depth-recover/) | Provided local PDF, p. 3, Figure 2: proposed method |
| LanCOPE (RA-L 2025) | [Publisher](https://ieeexplore.ieee.org/document/11027672), [UWA record](https://research-repository.uwa.edu.au/en/publications/lancope-language-guided-category-level-object-pose-estimation-fro/) | Provided local PDF, p. 3, Figure 1: LanCOPE workflow |
| SinRef-6D (T-RO 2026) | [Publisher](https://ieeexplore.ieee.org/document/11488938), [author repository](https://github.com/CNJianLiu/SinRef-6D) | [arXiv v4, Figure 2: SinRef-6D framework](https://arxiv.org/html/2503.05578v4#S3.F2) |
| Depth fusion (CAC 2023) | [Publisher](https://ieeexplore.ieee.org/document/10451707), [Crossref metadata](https://api.crossref.org/works/10.1109/CAC59555.2023.10451707) | Provided local PDF, p. 2, Figure 1: lightweight pose estimation network |
| Visual-tactile material recognition (EAAI 2025) | [Publisher](https://www.sciencedirect.com/science/article/pii/S0952197625019943) | Local text cover: `files/VisualTactile/cover.svg` |

Only the visual-tactile material recognition paper still uses a typography-only cover, not a figure from the paper. To replace it, add the actual preview under `files/VisualTactile/`, update `media.src` in its JSON file, and rebuild. The four figures extracted from full local PDFs were rendered directly at 220 dpi with their contents unchanged, excluding surrounding article text and captions. GenHOI's standalone framework PDF was rendered at 180 dpi. Downloaded source images are preserved without distortion or cropping.

MH6D retains the supplied 2024 early-access year; its author repository also labels the later issue as TNNLS 2025. MonoDiff9D uses the verified ICRA 2025 venue rather than only the preprint label. SinRef-6D is listed only as the 2026 T-RO article, using the journal version's title and author order.

### CADRE preview rendering

The current preview was rendered on 2026-12-05 in Isaac Sim 5.1.0 on an RTX 4090. It uses the same Franka Panda USD referenced by the official `Isaac-Stack-Cube-Franka-v0` task. The table is at `(0.5, 0, 0)`, rotated 90 degrees around Z, matching the task configuration. Materials and robot geometry come from the USD assets, not an image generator. Studio lighting and a wider camera are used for the preview.

The pose source is the owner's `stack_isaaclab_reference.npz` deployment reference, frames 611 and 630 (episode 1, steps 10 and 29). The selected state arrays are included in `files/CADRE/isaac/states.npz`. They show grasp/lift and placement/release within one recovered-policy rollout, rather than a failed-checkpoint versus repaired-checkpoint comparison; the image labels describe these physical events. Restored gripper positions differ from the recorded values by 0.167 mm and 0.041 mm. `render.json` records the source hash, exact joint and object states, camera, original asset paths, and output hashes.

Use Isaac Sim's `python.sh` to run `scripts/render_cadre_isaac.py`; it requires local copies of the [official Panda assets](https://omniverse-content-production.s3-us-west-2.amazonaws.com/Assets/Isaac/5.1/Isaac/IsaacLab/Robots/FrankaEmika/panda_instanceable.usd) and their relative dependencies, plus SeattleLabTable and block assets under the Isaac `Props` directory. The owner's installed materials/props archive supplies the latter. The robot, table and block models are not vendored in this homepage repository.

```bash
/path/to/isaac-sim/python.sh scripts/render_cadre_isaac.py \
  --robot-usd /path/to/FrankaEmika/panda_instanceable.usd \
  --props-root /path/to/Isaac/Props \
  --reference files/CADRE/isaac/states.npz \
  --output /path/to/render-output
python3 scripts/compose_cadre_preview.py \
  --lift /path/to/render-output/frame_0611.png \
  --placed /path/to/render-output/frame_0630.png \
  --output files/CADRE/CADRE_isaac_preview.png
```

The composition script only scales and arranges the two complete RGB renders and adds text, an arrow and milestone markers. It does not repaint robot or object pixels. Keep the Replicator timeline resume and gripper-position check in the renderer: changing an articulation while the timeline is paused can otherwise leave stale visual link transforms.

## Build checks

```bash
python3 scripts/build.py
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s scripts -p 'test_build.py'
git diff --check
```

The build validates publication filenames and required fields, checks referenced local assets, and formats HTML while preserving inline text and intentional line breaks. The preview server runs the same build when content sources change.

Check the page at desktop and phone widths after layout changes. Confirm the navigation and both publication filters work before publishing.

## GitHub Pages

The intended URL is `https://huiyang0613.github.io/`. There is no custom domain and no `CNAME` file. Keep `.nojekyll` at the publishing root.

When the new version is ready, commit and push `main`, then select **Deploy from a branch → main → /(root)** in Pages settings. If the repository currently uses a Jekyll GitHub Actions workflow, switch its Pages source to Deploy from a branch as part of that release. The static branch intentionally has no Jekyll workflow.

To restore the archived site, select **legacy-jekyll → /(root)** as the publishing source. The archived Jekyll source and its complete history are retained independently; merging it into `main` is unnecessary.
