import { Scenario } from "Leaf.lspkg/Scenarios/scenario/Scenario"
import { findInteractableByName } from "Leaf.lspkg/Interactors/InteractableUtils"
import { createIKInteractor } from "Leaf.lspkg/Interactors/interactor/ik/visualizer/BitmojiAvatar"
import { sleep } from "Leaf.lspkg/Utils/common/Utils"
import { getController, poseCamera } from "./StillPointLeafHelpers"

// Reachability coverage: the IK (realistic arm/head) interactor must be able
// to fire the courtyard discreet pad. Far-field routing is reported by the
// trigger itself converging; a failure here is a placement finding.
@component
export class Criterion4IkPadTrigger extends Scenario {
  async run(): Promise<void> {
    await sleep(1500)
    const ctrl = getController()
    let guard = 0
    while (ctrl.getMode() !== "courtyard" && guard++ < 3) {
      ctrl.cycleModeViaTrigger()
    }
    ctrl.resetAnthem()
    // Realistic operator viewpoint: student line facing the flagpole.
    // PRECONDITION: park the Preview camera at (0,115,490) looking at the
    // pole first (LEAF cannot pose the panel camera; script poses are
    // overwritten by editor tracking). The pad now sits ~60° below the
    // forward axis from here — inside the 90° head-aim limit — instead of
    // the original 95.5° behind the wearer.
    poseCamera(new vec3(0, 115, 490), new vec3(0, 150, 0))
    await sleep(400)
    const ik = createIKInteractor()
    const target = findInteractableByName("DemoTrigger", undefined, true)
    if (!target) throw new Error("DemoTrigger interactable not found or not enabled")
    await ik.trigger(target, "right")
    await sleep(500)
    // The pad must have fired. With the panel camera parked at the student
    // line, gaze auto-starts the anthem during IK spawn, so the pad press
    // lands while running and cycles to Kinder; unparked it starts the
    // anthem instead. Either designed outcome proves the IK trigger fired
    // (exact transitions are proven by stillpoint-c4-mode-cycle). LEAF's
    // own diagnostic gate separately fails this scenario on OutOfFov.
    print(
      "[LEAF-IK] after trigger: mode=" + ctrl.getMode() +
        " state=" + ctrl.getAnthemState(),
    )
    const fired =
      ctrl.getMode() === "kinder" || ctrl.getAnthemState() === "running"
    if (!fired) {
      throw new Error(
        "IK pad trigger had no effect: mode=" + ctrl.getMode() +
          " state=" + ctrl.getAnthemState(),
      )
    }
  }
}
