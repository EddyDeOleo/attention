import { Scenario } from "Leaf.lspkg/Scenarios/scenario/Scenario"
import { expect } from "Leaf.lspkg/Utils/common/Expect"
import { sleep } from "Leaf.lspkg/Utils/common/Utils"
import {
  getController,
  mustFind,
  tapPad,
  waitFor,
} from "./StillPointLeafHelpers"

// Criterion 3: halo breathes within +/-10%, arc fills 0%->100%, then both
// fade away quietly (no scores/text: checked by halo hiding + state done).
@component
export class Criterion3BreathComplete extends Scenario {
  async run(): Promise<void> {
    await sleep(1500)
    const ctrl = getController()
    ctrl.resetAnthem()
    await tapPad("DemoTrigger")
    expect(ctrl.getAnthemState()).toBe("running")
    await sleep(1500)
    expect(ctrl.getFade()).toBeGreaterThan(0.9)

    const p0 = ctrl.getAnthemProgress()
    let minS = Number.POSITIVE_INFINITY
    let maxS = Number.NEGATIVE_INFINITY
    for (let i = 0; i < 26; i++) {
      const s = ctrl.getHaloScale()
      if (s < minS) minS = s
      if (s > maxS) maxS = s
      expect(s).toBeGreaterThan(0.89)
      expect(s).toBeLessThan(1.11)
      await sleep(120)
    }
    expect(maxS - minS).toBeGreaterThan(0.04)
    const p1 = ctrl.getAnthemProgress()
    expect(p1 - p0).toBeGreaterThan(0.05)
    expect(mustFind("ProgressArc").enabled).toBe(true)

    await waitFor("anthem fadingOut", 25000, () =>
      ctrl.getAnthemState() === "fadingOut",
    )
    await waitFor("anthem done + halo hidden", 8000, () =>
      ctrl.getAnthemState() === "done",
    )
    expect(mustFind("HaloGroup").enabled).toBe(false)
    expect(ctrl.getAnthemProgress()).toBe(0)
  }
}
