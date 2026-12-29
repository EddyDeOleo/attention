import { Scenario } from "Leaf.lspkg/Scenarios/scenario/Scenario"
import { expect } from "Leaf.lspkg/Utils/common/Expect"
import { sleep } from "Leaf.lspkg/Utils/common/Utils"
import {
  getController,
  mustFind,
  tapPad,
  waitFor,
} from "./StillPointLeafHelpers"

// Criterion 4: the discreet trigger cycles Courtyard -> Kinder -> Cafeteria
// in the same school, each cue anchored at its physical spot.
@component
export class Criterion4ModeCycle extends Scenario {
  async run(): Promise<void> {
    await sleep(1500)
    const ctrl = getController()
    ctrl.resetAnthem()
    // Normalize to courtyard regardless of shared prior state.
    let guard = 0
    while (ctrl.getMode() !== "courtyard" && guard++ < 3) {
      ctrl.cycleModeViaTrigger()
    }
    ctrl.resetAnthem()
    expect(ctrl.getMode()).toBe("courtyard")

    // Courtyard pad: start anthem, then press again to move on.
    await tapPad("DemoTrigger")
    expect(ctrl.getAnthemState()).toBe("running")
    await tapPad("DemoTrigger")
    await waitFor("mode kinder", 3000, () => ctrl.getMode() === "kinder")
    expect(mustFind("KinderCueGroup").enabled).toBe(true)
    expect(mustFind("HaloGroup").enabled).toBe(false)
    const kinderPos = mustFind("KinderCueGroup").getTransform().getWorldPosition()
    expect(kinderPos.x).toBeCloseTo(1470, 0)
    expect(kinderPos.y).toBeCloseTo(125, 0)
    expect(kinderPos.z).toBeCloseTo(2300, 0)

    await tapPad("DemoTriggerKinder")
    await waitFor("mode cafeteria", 3000, () => ctrl.getMode() === "cafeteria")
    expect(mustFind("CafeteriaCueGroup").enabled).toBe(true)
    expect(mustFind("KinderCueGroup").enabled).toBe(false)
    const cafePos = mustFind("CafeteriaCueGroup").getTransform().getWorldPosition()
    expect(cafePos.x).toBeCloseTo(-1042, 0)
    expect(cafePos.y).toBeCloseTo(112, 0)
    expect(cafePos.z).toBeCloseTo(-590, 0)
  }
}
