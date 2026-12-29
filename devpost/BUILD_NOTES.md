# StillPoint build notes (placeholder phase)

Built in Lens Studio 5.23.2 on the legacy package line
(`SpectaclesInteractionKit` 2.0.0 / `SpectaclesUIKit` 2.0.0, installed names).
Target: Spectacles. All units cm, Y-up, flagpole at origin.

## Placeholder anchors — drop the Blender school onto these

Parent/import the Blender model under `SchoolRoot` at identity transform.
Keep these world spots (they are the cue anchors) or move the cue groups to
match the model:

| Anchor | World position | Real-world size |
|---|---|---|
| `FlagpoleAnchor` / `Flagpole` | (0,0,0) | pole Ø12 × 900 high, base Ø120 × 14 |
| `HaloGroup` (halo+arc rig) | (0,150,0) | halo Ø50 (r25, tube Ø3.6 + glow shell Ø6.8), arc Ø66 (r33, tube Ø2.2) |
| `StudentLineAnchor` | (0,0,450) | gaze spot 4.5 m from pole, eye ~115 |
| `KinderAnchor` board | (2000,175,-134) | board 320×125, frame 340×140 |
| `KinderAnchor` desk | (2000,72,120) | desk top 65×45 at y72 |
| `KinderCueGroup` | (2000,125,120) | ring Ø32 above desk + panel 76×28 "Look here" |
| `CafeteriaAnchor` table/tray | (-2000,75..80,100) | table 140×70 top y75, tray 37×27 |
| `CafeteriaCueGroup` | (-2000,112,100) | 3 chips 18/18/26×10 above tray, Eat/Wipe/Clear tray |

Cream massing walls (#E8DC9D) and sky columns (#73B8D4) are scale hints only;
delete them when the Blender buildings land. Ground box is 8000×8000.

## Demo operation (preview recording)

1. Courtyard: move camera to the student line (0,115,450) facing the pole.
   After ~1.5 s the halo fades in and the arc fills over 20 s (`anthemDurationSec`).
2. Discreet floor pads (IK Interactable, click/pinch in preview):
   `DemoTrigger` (48,11,378), `DemoTriggerKinder` (2070,16,330),
   `DemoTriggerCafeteria` (-1930,16,330).
   Courtyard pad starts the anthem; pressing again while running moves to
   Kínder. Kínder pad moves to Cafeteria. Cafeteria pad advances
   Eat → Wipe → Clear tray → cue hides → next press returns to Courtyard.

## LEAF tests (Assets/Tests/, Leaf 2.0.2)

| Scenario | Criterion | Result |
|---|---|---|
| stillpoint-c1-gaze-start | 1 gaze/proximity start | passed |
| stillpoint-c2-anchored-scale | 2 scale + anchored depth | passed |
| stillpoint-c3-breath-complete | 3 breathing ±10%, fill, fade-out | passed |
| stillpoint-c4-mode-cycle | 4 trigger cycles 3 modes | passed |
| stillpoint-c4-ik-pad-trigger | 4 IK reachability (extra) | passed (clean, no out_of_fov diagnostic) |
| stillpoint-c5-cafeteria-steps | 5 Eat→Wipe→Clear tray | passed |

Logic proven in preview. Feel unproven: comfort on real glasses, child eye
height vs preview camera, real anthem-length timing, IK pad reach from a
real wearer viewpoint (pads are operator-only by design).

Notes:
- C1/IK precondition: LEAF cannot pose the panel camera (script poses are
  overwritten by editor tracking), so park the Preview camera at the student
  line (0,115,450 facing the pole) before running stillpoint-c1-gaze-start
  and stillpoint-c4-ik-pad-trigger.
- DemoTrigger sits ~60° below the forward axis from the student line (inside
  IK's 90° head-aim limit; the original spot was 95.5° and recorded
  out_of_fov). It stays below the hero frame, so the recording stays clean.
- Halo/arc are additive MeshBuilder tubes; alphas are tuned low
  (halo 0.32, glow 0.07, arc 0.55 saturated amber) because front+back of the
  ring overlap edge-on at eye level — raise them and the ring blows out white.
- Cafeteria chips are translucent Normal-blend (saturated tints read on the
  additive display better than pale additive chips over bright walls); the
  62 cm row fits the portrait frame from the standing spot with margin.
- Kinder "Look here" is bright cream text on a translucent amber backing
  panel (SP_HaloMat); ring is additive at alpha 0.4.
- Preview captures: devpost/captures/hero-capture-2.png (anthem running),
  kinder-capture.png, cafeteria-capture.png.
