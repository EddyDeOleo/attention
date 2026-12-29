import { Scenario } from "Leaf.lspkg/Scenarios/scenario/Scenario"
import { expect } from "Leaf.lspkg/Utils/common/Expect"
import { sleep } from "Leaf.lspkg/Utils/common/Utils"
import {
  HALO_POS,
  STUDENT_LINE_POS,
  getController,
  mustFind,
  poseCamera,
  waitFor,
} from "./StillPointLeafHelpers"

// Criterion 1: at the student line (~4.5 m), facing the flagpole for ~1.5 s
// smoothly starts the halo + arc with no menus/buttons in the way.
// PRECONDITION: park the Lens Studio Preview camera at the student line
// first (position 0,115,450 looking at the pole, e.g. WASD + mouse, or the
// MovePreviewCamera MCP tool). LEAF scenarios cannot pose the panel camera:
// script writes to the Camera Object are overwritten by editor tracking, so
// this scenario measures gaze from wherever the panel camera actually is.
@component
export class Criterion1GazeStart extends Scenario {
  async run(): Promise<void> {
    await sleep(1500)
    const ctrl = getController()
    ctrl.resetAnthem()
    poseCamera(STUDENT_LINE_POS, HALO_POS)
    await sleep(300)
    print("[LEAF-C1] gaze debug: " + ctrl.getGazeDebug())
    if (!ctrl.isGazeOnFlagpole()) {
      throw new Error(
        "Preview camera is not at the student line facing the flagpole. " +
          "Park it at (0,115,450) looking at (0,150,0), then rerun. Debug: " +
          ctrl.getGazeDebug(),
      )
    }
    expect(ctrl.getMode()).toBe("courtyard")
    expect(mustFind("HaloGroup").enabled).toBe(false)

    await waitFor("anthem auto-start via gaze", 5000, () =>
      ctrl.getAnthemState() === "running",
    )
    await sleep(300)
    expect(mustFind("HaloGroup").enabled).toBe(true)
    expect(mustFind("HaloRing").enabled).toBe(true)
    expect(ctrl.getAnthemProgress()).toBeLessThan(0.25)
  }
}
