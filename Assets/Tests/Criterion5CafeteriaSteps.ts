import { Scenario } from "Leaf.lspkg/Scenarios/scenario/Scenario"
import { expect } from "Leaf.lspkg/Utils/common/Expect"
import { sleep } from "Leaf.lspkg/Utils/common/Utils"
import {
  getController,
  mustFind,
  tapPad,
  waitFor,
} from "./StillPointLeafHelpers"

function chipScaleX(name: string): number {
  return mustFind(name).getTransform().getLocalScale().x
}

function chipText(name: string): string {
  const obj = mustFind(name)
  const text = obj.getComponent("Component.Text") as Text
  if (!text) throw new Error("No Text component on " + name)
  return text.text
}

// Criterion 5: cafeteria trigger advances Eat -> Wipe -> Clear tray, one
// highlighted at a time, then the cue hides quietly.
@component
export class Criterion5CafeteriaSteps extends Scenario {
  async run(): Promise<void> {
    await sleep(1500)
    const ctrl = getController()
    let guard = 0
    while (ctrl.getMode() !== "cafeteria" && guard++ < 4) {
      ctrl.cycleModeViaTrigger()
    }
    await waitFor("cafeteria mode", 3000, () => ctrl.getMode() === "cafeteria")

    // Re-enter cleanly so step starts at Eat regardless of prior state.
    ctrl.cycleModeViaTrigger() // -> courtyard
    ctrl.cycleModeViaTrigger() // -> kinder
    ctrl.cycleModeViaTrigger() // -> cafeteria (step reset to 0)
    expect(ctrl.getCafeteriaStep()).toBe(0)
    expect(mustFind("CafeteriaCueGroup").enabled).toBe(true)
    expect(chipText("ChipEatText")).toBe("Eat")
    expect(chipText("ChipWipeText")).toBe("Wipe")
    expect(chipText("ChipClearText")).toBe("Clear tray")
    expect(chipScaleX("ChipEat")).toBeGreaterThan(chipScaleX("ChipWipe"))

    let before = ctrl.getCafeteriaStep()
    await tapPad("DemoTriggerCafeteria")
    expect(ctrl.getCafeteriaStep()).toBe(before + 1)
    expect(chipScaleX("ChipWipe")).toBeGreaterThan(chipScaleX("ChipEat"))

    before = ctrl.getCafeteriaStep()
    await tapPad("DemoTriggerCafeteria")
    expect(ctrl.getCafeteriaStep()).toBe(before + 1)
    expect(chipScaleX("ChipClear")).toBeGreaterThan(chipScaleX("ChipWipe"))

    before = ctrl.getCafeteriaStep()
    await tapPad("DemoTriggerCafeteria")
    expect(ctrl.getCafeteriaStep()).toBe(before + 1)
    expect(mustFind("CafeteriaCueGroup").enabled).toBe(false)
  }
}
