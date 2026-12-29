import { DefaultLeafInteractor } from "Leaf.lspkg/Interactors/interactor/DefaultLeafInteractor"
import { findInteractableByName } from "Leaf.lspkg/Interactors/InteractableUtils"
import { findSceneObjectByName, sleep } from "Leaf.lspkg/Utils/common/Utils"
import { StillPointController } from "../Scripts/StillPointController"

export function getController(): StillPointController {
  const obj = findSceneObjectByName("StillPointController")
  if (!obj) throw new Error("StillPointController object not found")
  const ctrl = obj.getComponent(
    StillPointController.getTypeName(),
  ) as StillPointController
  if (!ctrl) throw new Error("StillPointController component not found")
  return ctrl
}

export function poseCamera(pos: vec3, lookAt: vec3): void {
  const cam = findSceneObjectByName("Camera Object")
  if (!cam) throw new Error("Camera Object not found")
  const dir = lookAt.sub(pos).normalize()
  cam.getTransform().setWorldPosition(pos)
  cam.getTransform().setWorldRotation(quat.lookAt(dir, vec3.up()))
}

export const STUDENT_LINE_POS = new vec3(0, 115, 490)
export const HALO_POS = new vec3(0, 150, 0)
export const KINDER_STUDENT_POS = new vec3(1470, 115, 2420)
export const KINDER_BOARD_POS = new vec3(1470, 110, 2220)
export const CAFE_STUDENT_POS = new vec3(-1042, 115, -490)
export const CAFE_TRAY_POS = new vec3(-1042, 95, -590)

export async function tapPad(padName: string): Promise<void> {
  const interactor = new DefaultLeafInteractor()
  const target = findInteractableByName(padName, undefined, true)
  if (!target) throw new Error("Interactable not found or not enabled: " + padName)
  await interactor.trigger(target)
  await sleep(400)
}

export async function waitFor(
  label: string,
  timeoutMs: number,
  cond: () => boolean,
): Promise<void> {
  const start = Date.now()
  while (Date.now() - start < timeoutMs) {
    if (cond()) return
    await sleep(120)
  }
  throw new Error("Timed out waiting for: " + label)
}

export function mustFind(name: string): SceneObject {
  const obj = findSceneObjectByName(name)
  if (!obj) throw new Error("SceneObject not found: " + name)
  return obj
}
