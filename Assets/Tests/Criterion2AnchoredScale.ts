import { Scenario } from "Leaf.lspkg/Scenarios/scenario/Scenario"
import { expect } from "Leaf.lspkg/Utils/common/Expect"
import { sleep } from "Leaf.lspkg/Utils/common/Utils"
import {
  HALO_POS,
  STUDENT_LINE_POS,
  getController,
  mustFind,
  poseCamera,
} from "./StillPointLeafHelpers"

// Criterion 2: halo sits at ~1.5 m on the pole at comfortable scale and stays
// world-anchored (not head-locked) when the camera shifts sideways.
@component
export class Criterion2AnchoredScale extends Scenario {
  async run(): Promise<void> {
    await sleep(1500)
    const ctrl = getController()
    ctrl.resetAnthem()
    poseCamera(STUDENT_LINE_POS, HALO_POS)
    await sleep(300)
    ctrl.startAnthem("leaf-c2")
    await sleep(1600)

    const halo = mustFind("HaloGroup")
    const haloPos = halo.getTransform().getWorldPosition()
    expect(haloPos.y).toBeCloseTo(150, 0)
    expect(haloPos.x).toBeCloseTo(0, 0)
    expect(haloPos.z).toBeCloseTo(0, 0)
    expect(mustFind("Flagpole").enabled).toBe(true)
    expect(mustFind("HaloRing").enabled).toBe(true)

    // Shift the wearer 60 cm sideways: halo must stay on the pole.
    poseCamera(new vec3(60, 115, 450), HALO_POS)
    await sleep(600)
    const shiftedPos = mustFind("HaloGroup").getTransform().getWorldPosition()
    expect(shiftedPos.y).toBeCloseTo(haloPos.y, 0)
    expect(shiftedPos.x).toBeCloseTo(haloPos.x, 0)
    expect(shiftedPos.z).toBeCloseTo(haloPos.z, 0)
    expect(ctrl.getAnthemState()).toBe("running")
  }
}
