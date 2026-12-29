import { Scenario } from "Leaf.lspkg/Scenarios/scenario/Scenario"
import { expect } from "Leaf.lspkg/Utils/common/Expect"
import { sleep } from "Leaf.lspkg/Utils/common/Utils"
import {
  getController,
  mustFind,
  tapPad,
  waitFor,
} from "./StillPointLeafHelpers"

// Criterion 6: interacting with either teacher (pinch/tap trigger on the
// runtime-wired Interactable) shows their floating speech card; the courtyard
// teacher also starts the anthem highlight.
@component
export class Criterion6TeacherInteract extends Scenario {
  async run(): Promise<void> {
    await sleep(1500)
    const ctrl = getController()
    ctrl.resetAnthem()

    await tapPad("Teacher")
    await waitFor("courtyard teacher card", 3000, () =>
      mustFind("TeacherCardCourtyard").enabled === true,
    )
    expect(mustFind("TeacherCardCourtyard").enabled).toBe(true)
    const courtText = mustFind("TeacherCardCourtyardText").getComponent(
      "Component.Text",
    ) as Text
    expect(courtText.text.includes("flag")).toBe(true)
    expect(ctrl.getAnthemState()).toBe("running")

    await tapPad("Cafeteria_Teacher")
    await waitFor("cafeteria teacher card", 3000, () =>
      mustFind("TeacherCardCafeteria").enabled === true,
    )
    expect(mustFind("TeacherCardCafeteria").enabled).toBe(true)
    const cafeText = mustFind("TeacherCardCafeteriaText").getComponent(
      "Component.Text",
    ) as Text
    expect(cafeText.text.includes("tray")).toBe(true)
  }
}
