// StillPoint — calm world-anchored cues inside one continuous 3D school.
// Hero: breathing halo + progress arc around the flagpole (Courtyard/Anthem).
// Modes cycle Courtyard -> Kinder -> Cafeteria via discreet floor pads
// (DemoTrigger / DemoTriggerKinder / DemoTriggerCafeteria, IK Interactable).
// All units are centimeters. Anchors are placeholders for the Blender school:
//   FlagpoleAnchor (0,0,0) pole 900cm, halo center y=150 r=25, arc r=33
//   StudentLineAnchor (0,0,450) gaze spot ~4.5m from pole, child eye ~115cm
//   KinderAnchor (2000,0,0) board 320x125 at z=-134, desk top y=72 at z=120
//   CafeteriaAnchor (-2000,0,0) table top y=75, tray 37x27 at z=100
import { Interactable } from "SpectaclesInteractionKit.lspkg/Components/Interaction/Interactable/Interactable"

const HALO_RADIUS = 21
const HALO_TUBE = 1.8
const GLOW_TUBE = 2.6
const ARC_RADIUS = 28
const ARC_TUBE = 1.1
const KINDER_RING_RADIUS = 16
const KINDER_RING_TUBE = 1.6
const GAZE_DWELL_SEC = 1.5
const GAZE_MAX_ANGLE_DEG = 28
const GAZE_MIN_DIST_CM = 300
const GAZE_MAX_DIST_CM = 650
const FADE_IN_SEC = 1.2
const FADE_OUT_SEC = 1.4
const BREATH_PERIOD_SEC = 5

type RingColor = [number, number, number, number]

// Tube swept along a horizontal circle segment (center ring in XZ plane).
// a measured from +Z (toward the student line), filling toward +X.
function buildRingSegment(
  builder: MeshBuilder,
  radius: number,
  tubeR: number,
  a0: number,
  a1: number,
  segs: number,
  col: RingColor,
): void {
  const radial = 10
  const stride = radial + 1
  const rings = Math.max(2, segs + 1)
  for (let i = 0; i < rings; i++) {
    const a = a0 + ((a1 - a0) * i) / (rings - 1)
    const sa = Math.sin(a)
    const ca = Math.cos(a)
    const cx = radius * sa
    const cz = radius * ca
    for (let j = 0; j <= radial; j++) {
      const t = (j / radial) * Math.PI * 2
      const ct = Math.cos(t)
      const st = Math.sin(t)
      const nx = sa * ct
      const ny = st
      const nz = ca * ct
      builder.appendVerticesInterleaved([
        cx + nx * tubeR, ny * tubeR, cz + nz * tubeR,
        nx, ny, nz,
        col[0], col[1], col[2], col[3],
      ])
    }
  }
  const indices: number[] = []
  for (let i = 0; i < rings - 1; i++) {
    for (let j = 0; j < radial; j++) {
      const bl = i * stride + j
      const br = bl + stride
      const tr = bl + stride + 1
      const tl = bl + 1
      indices.push(bl, br, tr, bl, tr, tl)
    }
  }
  builder.appendIndices(indices)
}

function findChild(parent: SceneObject, name: string): SceneObject | null {
  for (let i = 0; i < parent.getChildrenCount(); i++) {
    const child = parent.getChild(i)
    if (child.name === name) return child
  }
  return null
}

function findInScene(name: string): SceneObject | null {
  const findDeep = (obj: SceneObject): SceneObject | null => {
    if (obj.name === name) return obj
    for (let i = 0; i < obj.getChildrenCount(); i++) {
      const hit = findDeep(obj.getChild(i))
      if (hit) return hit
    }
    return null
  }
  for (let i = 0; i < global.scene.getRootObjectsCount(); i++) {
    const hit = findDeep(global.scene.getRootObject(i))
    if (hit) return hit
  }
  return null
}

function newRingBuilder(): MeshBuilder {
  const builder = new MeshBuilder([
    { name: "position", components: 3 },
    { name: "normal", components: 3, normalized: true },
    { name: "color", components: 4 },
  ])
  builder.topology = MeshTopology.Triangles
  builder.indexType = MeshIndexType.UInt16
  return builder
}

const CHIP_BASE_SCALE: vec3[] = [
  new vec3(18, 10, 2),
  new vec3(18, 10, 2),
  new vec3(26, 10, 2),
]

@component
export class StillPointController extends BaseScriptComponent {
  @input
  @hint("FlagpoleAnchor root (halo world target is HaloGroup)")
  flagpoleAnchor!: SceneObject

  @input
  @hint("HaloGroup at y=150 on the pole; children HaloRing/ProgressArc/caps")
  haloGroup!: SceneObject

  @input
  @hint("KinderCueGroup (ring + panel) above the desk")
  kinderCueGroup!: SceneObject

  @input
  @hint("CafeteriaCueGroup with ChipEat/ChipWipe/ChipClear + texts")
  cafeteriaCueGroup!: SceneObject

  @input
  @hint("TeacherCardCourtyard speech card above courtyard teacher")
  teacherCardCourtyard!: SceneObject

  @input
  @hint("TeacherCardCafeteria speech card above cafeteria teacher")
  teacherCardCafeteria!: SceneObject

  @input
  @hint("Anthem arc duration in seconds (brief default 20)")
  anthemDurationSec: number = 20

  private mode: string = "courtyard"
  private anthemState: string = "idle"
  private progress: number = 0
  private fade: number = 0
  private gazeTime: number = 0
  private pulseScale: number = 1
  private cafeStep: number = 0
  private timeAlive: number = 0
  private lastArcBucket: number = -1

  private haloRingObj: SceneObject | null = null
  private haloGlowObj: SceneObject | null = null
  private arcObj: SceneObject | null = null
  private arcStartCap: SceneObject | null = null
  private arcEndCap: SceneObject | null = null
  private kinderRingObj: SceneObject | null = null
  private chips: SceneObject[] = []
  private chipTexts: SceneObject[] = []
  private haloMat: Material | null = null
  private glowMat: Material | null = null
  private arcMat: Material | null = null
  private kinderMat: Material | null = null
  private chipMats: Material[] = []
  private arcBuilder: MeshBuilder | null = null
  private cameraObj: SceneObject | null = null
  private teacherParts: { obj: SceneObject; base: vec3 }[] = []
  private teacherCardHideAt: number = -1
  private cafeCardHideAt: number = -1
  private teacherDwell: number = 0
  private cafeTeacherDwell: number = 0
  private teacherCooldownUntil: number = 0
  private cafeTeacherCooldownUntil: number = 0
  private courtyardTeacherMain: SceneObject | null = null
  private cafeteriaTeacherMain: SceneObject | null = null
  private courtyardHeadAnchor: SceneObject | null = null
  private cafeteriaHeadAnchor: SceneObject | null = null
  private courtyardPlayer: AnimationPlayer | null = null
  private cafeteriaPlayer: AnimationPlayer | null = null
  private seatedPlayers: AnimationPlayer[] = []
  private courtyardHeadDelta: vec3 = new vec3(0, 160, 0)
  private cafeteriaHeadDelta: vec3 = new vec3(0, 152, 0)

  onAwake(): void {
    this.createEvent("OnStartEvent").bind(() => this.onStart())
    this.createEvent("UpdateEvent").bind(() => this.onUpdate())
  }

  private log(msg: string): void {
    print("[StillPoint] " + msg)
  }

  private setupAdditive(obj: SceneObject | null): Material | null {
    if (!obj) return null
    const rmv = obj.getComponent("Component.RenderMeshVisual") as RenderMeshVisual
    if (!rmv || isNull(rmv.mainMaterial)) {
      this.log("missing material on " + obj.name)
      return null
    }
    const mat = rmv.mainMaterial.clone()
    rmv.clearMaterials()
    rmv.addMaterial(mat)
    try {
      const pass = mat.mainPass as any
      pass.blendMode = BlendMode.Add
      pass.depthWrite = false
      pass.twoSided = true
    } catch (e) {
      this.log("pass setup failed on " + obj.name)
    }
    return mat
  }

  private setupChipMaterial(obj: SceneObject | null): Material | null {
    if (!obj) return null
    const rmv = obj.getComponent("Component.RenderMeshVisual") as RenderMeshVisual
    if (!rmv || isNull(rmv.mainMaterial)) return null
    const mat = rmv.mainMaterial.clone()
    rmv.clearMaterials()
    rmv.addMaterial(mat)
    try {
      const pass = mat.mainPass as any
      pass.blendMode = BlendMode.Normal
      pass.depthWrite = false
      pass.twoSided = true
    } catch (e) {
      this.log("chip pass setup failed on " + obj.name)
    }
    return mat
  }

  private onStart(): void {
    this.haloRingObj = findChild(this.haloGroup, "HaloRing")
    this.haloGlowObj = findChild(this.haloGroup, "HaloGlow")
    this.arcObj = findChild(this.haloGroup, "ProgressArc")
    this.arcStartCap = findChild(this.haloGroup, "ArcStartCap")
    this.arcEndCap = findChild(this.haloGroup, "ArcEndCap")
    this.kinderRingObj = findChild(this.kinderCueGroup, "KinderCueRing")
    const chipNames = ["ChipEat", "ChipWipe", "ChipClear"]
    const textNames = ["ChipEatText", "ChipWipeText", "ChipClearText"]
    this.chips = []
    this.chipTexts = []
    this.chipMats = []
    for (let i = 0; i < 3; i++) {
      const chip = findChild(this.cafeteriaCueGroup, chipNames[i])
      this.chips.push(chip as SceneObject)
      this.chipTexts.push(findChild(this.cafeteriaCueGroup, textNames[i]) as SceneObject)
      const m = this.setupChipMaterial(chip)
      if (m) this.chipMats.push(m)
    }
    this.haloMat = this.setupAdditive(this.haloRingObj)
    this.glowMat = this.setupAdditive(this.haloGlowObj)
    this.arcMat =
      this.setupAdditive(this.arcObj) ||
      this.setupAdditive(this.arcStartCap) ||
      this.setupAdditive(this.arcEndCap)
    if (this.arcStartCap && this.arcMat) {
      const rmv = this.arcStartCap.getComponent(
        "Component.RenderMeshVisual",
      ) as RenderMeshVisual
      rmv.clearMaterials()
      rmv.addMaterial(this.arcMat)
    }
    if (this.arcEndCap && this.arcMat) {
      const rmv = this.arcEndCap.getComponent(
        "Component.RenderMeshVisual",
      ) as RenderMeshVisual
      rmv.clearMaterials()
      rmv.addMaterial(this.arcMat)
    }
    this.kinderMat = this.setupAdditive(this.kinderRingObj)
    if (this.kinderMat) {
      try {
        ;(this.kinderMat.mainPass as any).baseColor = new vec4(1, 0.85, 0.55, 0.4)
      } catch (e) { /* authored halo color remains */ }
    }
    this.buildStaticRings()
    this.wirePads()
    this.wireTeachers()
    this.setupCharacterAnimations()
    this.applyModeVisibility()
    this.haloGroup.enabled = false
    this.log(
      "ready mode=" + this.mode +
      " chips=" + this.chips.length +
      " halo=" + (this.haloRingObj ? "ok" : "missing") +
      " arc=" + (this.arcObj ? "ok" : "missing") +
      " teachers=" + this.teacherParts.length,
    )
  }

  private buildStaticRings(): void {
    if (this.haloRingObj) {
      const b = newRingBuilder()
      buildRingSegment(b, HALO_RADIUS, HALO_TUBE, 0, Math.PI * 2, 64, [1, 0.82, 0.5, 1])
      const rmv = this.haloRingObj.getComponent(
        "Component.RenderMeshVisual",
      ) as RenderMeshVisual
      rmv.mesh = b.getMesh()
      b.updateMesh()
    }
    if (this.haloGlowObj) {
      const b = newRingBuilder()
      buildRingSegment(b, HALO_RADIUS, GLOW_TUBE, 0, Math.PI * 2, 48, [1, 0.9, 0.7, 1])
      const rmv = this.haloGlowObj.getComponent(
        "Component.RenderMeshVisual",
      ) as RenderMeshVisual
      rmv.mesh = b.getMesh()
      b.updateMesh()
    }
    if (this.kinderRingObj) {
      const b = newRingBuilder()
      buildRingSegment(b, KINDER_RING_RADIUS, KINDER_RING_TUBE, 0, Math.PI * 2, 48, [1, 0.82, 0.5, 1])
      const rmv = this.kinderRingObj.getComponent(
        "Component.RenderMeshVisual",
      ) as RenderMeshVisual
      rmv.mesh = b.getMesh()
      b.updateMesh()
    }
    this.arcBuilder = newRingBuilder()
    if (this.arcObj) {
      const rmv = this.arcObj.getComponent(
        "Component.RenderMeshVisual",
      ) as RenderMeshVisual
      rmv.mesh = this.arcBuilder.getMesh()
      this.rebuildArc(0)
    }
  }

  private wirePads(): void {
    const padNames = ["DemoTrigger", "DemoTriggerKinder", "DemoTriggerCafeteria"]
    for (let i = 0; i < padNames.length; i++) {
      const pad = findInScene(padNames[i])
      if (!pad) {
        this.log("pad missing: " + padNames[i])
        continue
      }
      let collider = pad.getComponent("Physics.ColliderComponent") as ColliderComponent
      if (!collider) {
        collider = pad.createComponent("Physics.ColliderComponent") as ColliderComponent
        const shape = Shape.createBoxShape()
        shape.size = new vec3(20, 12, 20)
        collider.shape = shape
      }
      let inter = pad.getComponent(Interactable.getTypeName()) as Interactable
      if (!inter) {
        inter = pad.createComponent(Interactable.getTypeName()) as Interactable
      }
      if (inter) {
        inter.onTriggerStart.add(() => this.onTriggerPressed(padNames[i]))
      }
    }
  }

  private getCamera(): SceneObject | null {
    if (this.cameraObj && !isNull(this.cameraObj)) return this.cameraObj
    this.cameraObj = findInScene("Camera Object")
    return this.cameraObj
  }

  private gazeSample(): { distCm: number; angleDeg: number; gazing: boolean } {
    const cam = this.getCamera()
    if (!cam || !this.flagpoleAnchor || !this.haloGroup) {
      return { distCm: -1, angleDeg: -1, gazing: false }
    }
    const camTr = cam.getTransform()
    const camPos = camTr.getWorldPosition()
    const polePos = this.flagpoleAnchor.getTransform().getWorldPosition()
    const haloPos = this.haloGroup.getTransform().getWorldPosition()
    const dx = camPos.x - polePos.x
    const dz = camPos.z - polePos.z
    const distCm = Math.sqrt(dx * dx + dz * dz)
    const toHalo = haloPos.sub(camPos)
    const len = toHalo.length
    if (len < 0.001) return { distCm, angleDeg: -1, gazing: false }
    const viewDir = camTr.getWorldRotation().multiplyVec3(new vec3(0, 0, -1))
    const angleDeg = (viewDir.angleTo(toHalo.uniformScale(1 / len)) * 180) / Math.PI
    const gazing =
      distCm >= GAZE_MIN_DIST_CM &&
      distCm <= GAZE_MAX_DIST_CM &&
      angleDeg <= GAZE_MAX_ANGLE_DEG
    return { distCm, angleDeg, gazing }
  }

  isGazeOnFlagpole(): boolean {
    return this.gazeSample().gazing
  }

  getGazeDebug(): string {
    const s = this.gazeSample()
    return (
      "distCm=" + s.distCm.toFixed(0) +
      " angleDeg=" + s.angleDeg.toFixed(1) +
      " gazing=" + s.gazing +
      " gazeTime=" + this.gazeTime.toFixed(2)
    )
  }

  private rebuildArc(p: number): void {
    if (!this.arcBuilder) return
    const bucket = Math.round(p * 50)
    if (bucket === this.lastArcBucket && p > 0 && p < 1) return
    this.lastArcBucket = bucket
    const b = this.arcBuilder
    const vc = b.getVerticesCount()
    if (vc > 0) b.eraseVertices(0, vc)
    const ic = b.getIndicesCount()
    if (ic > 0) b.eraseIndices(0, ic)
    const clamped = Math.max(0.001, Math.min(1, p))
    const endA = clamped * Math.PI * 2
    const segs = Math.max(2, Math.round(64 * clamped))
    buildRingSegment(b, ARC_RADIUS, ARC_TUBE, 0, endA, segs, [1, 0.72, 0.25, 1])
    b.updateMesh()
    if (this.arcStartCap) {
      this.arcStartCap.getTransform().setLocalPosition(new vec3(0, 0, ARC_RADIUS))
    }
    if (this.arcEndCap) {
      this.arcEndCap.getTransform().setLocalPosition(
        new vec3(ARC_RADIUS * Math.sin(endA), 0, ARC_RADIUS * Math.cos(endA)),
      )
    }
  }

  private applyFade(): void {
    if (this.haloMat) {
      const pass = this.haloMat.mainPass as any
      pass.baseColor = new vec4(1, 0.82, 0.5, 0.32 * this.fade)
      try { pass.opacity = this.fade } catch (e) { /* shader may not expose opacity */ }
    }
    if (this.arcMat) {
      const pass = this.arcMat.mainPass as any
      pass.baseColor = new vec4(1, 0.72, 0.25, 0.55 * this.fade)
      try { pass.opacity = this.fade } catch (e) { /* shader may not expose opacity */ }
    }
    if (this.glowMat) {
      const pass = this.glowMat.mainPass as any
      pass.baseColor = new vec4(1, 0.88, 0.62, 0.07 * this.fade)
      try { pass.opacity = this.fade } catch (e) { /* shader may not expose opacity */ }
    }
  }

  private updatePulse(): void {
    const s = 1 + 0.1 * Math.sin((this.timeAlive / BREATH_PERIOD_SEC) * Math.PI * 2)
    this.pulseScale = s
    if (this.haloRingObj) {
      this.haloRingObj.getTransform().setLocalScale(new vec3(s, s, s))
    }
    if (this.haloGlowObj) {
      this.haloGlowObj.getTransform().setLocalScale(new vec3(s, s, s))
    }
    if (this.kinderRingObj && this.mode === "kinder") {
      const ks = 1 + 0.06 * Math.sin((this.timeAlive / 6) * Math.PI * 2)
      this.kinderRingObj.getTransform().setLocalScale(new vec3(ks, ks, ks))
    }
  }

  private onUpdate(): void {
    const dt = getDeltaTime()
    this.timeAlive += dt
    if (this.mode === "courtyard") {
      if (this.anthemState === "idle" || this.anthemState === "done") {
        const s = this.gazeSample()
        if (s.gazing) {
          this.gazeTime += dt
          if (this.gazeTime >= GAZE_DWELL_SEC && this.anthemState === "idle") {
            this.startAnthem("gaze")
          }
        } else {
          this.gazeTime = 0
          if (this.anthemState === "done") this.anthemState = "idle"
        }
      }
    } else {
      this.gazeTime = 0
    }
    if (this.anthemState === "running") {
      const dur = Math.max(1, this.anthemDurationSec)
      this.progress = Math.min(1, this.progress + dt / dur)
      this.fade = Math.min(1, this.fade + dt / FADE_IN_SEC)
      this.rebuildArc(this.progress)
      this.applyFade()
      this.updatePulse()
      if (this.progress >= 1) {
        this.anthemState = "fadingOut"
        this.log("anthem complete, fading out")
      }
    } else if (this.anthemState === "fadingOut") {
      this.fade = Math.max(0, this.fade - dt / FADE_OUT_SEC)
      this.applyFade()
      this.updatePulse()
      if (this.fade <= 0) {
        this.anthemState = "done"
        this.progress = 0
        this.lastArcBucket = -1
        this.rebuildArc(0)
        this.haloGroup.enabled = false
        this.log("anthem done, halo hidden")
      }
    } else if (this.mode === "kinder") {
      this.updatePulse()
    }
    this.updateTeacherLife(dt)
  }

  private wireTeachers(): void {
    // headDelta: GLB part origins sit at template origins, not at the visible
    // body. Current GLB export places both teacher origins at their feet.
    const specs: {
      names: string[]
      card: SceneObject
      id: string
      headDelta: vec3
    }[] = [
      {
        names: ["Teacher", "Teacher.001", "Teacher.002", "Teacher.003"],
        card: this.teacherCardCourtyard,
        id: "courtyard",
        headDelta: new vec3(0, 160, 0),
      },
      {
        names: [
          "Cafeteria_Teacher",
          "Cafeteria_Teacher.001",
          "Cafeteria_Teacher.002",
          "Cafeteria_Teacher.003",
        ],
        card: this.teacherCardCafeteria,
        id: "cafeteria",
        headDelta: new vec3(0, 152, 0),
      },
    ]
    for (let si = 0; si < specs.length; si++) {
      const spec = specs[si]
      let main: SceneObject | null = null
      for (let i = 0; i < spec.names.length; i++) {
        const part = findInScene(spec.names[i])
        if (!part) continue
        this.teacherParts.push({
          obj: part,
          base: part.getTransform().getLocalPosition(),
        })
        if (!main) main = part
      }
      if (spec.id === "courtyard") {
        this.courtyardTeacherMain = main
        this.courtyardHeadAnchor =
          findInScene("Teacher_Armature") ?? main
        this.courtyardHeadDelta = spec.headDelta
      } else {
        this.cafeteriaTeacherMain = main
        this.cafeteriaHeadAnchor =
          findInScene("Cafeteria_Teacher_Armature") ?? main
        this.cafeteriaHeadDelta = spec.headDelta
      }
      if (spec.card) spec.card.enabled = false
      if (!main) {
        this.log("teacher missing: " + spec.id)
        continue
      }
      let collider = main.getComponent(
        "Physics.ColliderComponent",
      ) as ColliderComponent
      if (!collider) {
        collider = main.createComponent(
          "Physics.ColliderComponent",
        ) as ColliderComponent
        const shape = Shape.createBoxShape()
        shape.size = new vec3(0.9, 2.1, 0.9)
        collider.shape = shape
        ;(collider as unknown as { center: vec3 }).center = new vec3(
          0,
          1.05,
          0,
        )
      }
      const interactable = main.createComponent(
        Interactable.getTypeName(),
      ) as Interactable
      const self = this
      const teacherId = spec.id
      interactable.onTriggerStart.add(() => {
        self.interactTeacher(teacherId)
      })
    }
  }

  private findAnimPlayer(obj: SceneObject | null): AnimationPlayer | null {
    let cur: SceneObject | null = obj
    for (let depth = 0; cur && depth < 8; depth++) {
      const p = cur.getComponent("Component.AnimationPlayer") as AnimationPlayer
      if (p) return p
      cur = cur.getParent()
    }
    return null
  }

  private findClipName(player: AnimationPlayer, prefix: string): string | null {
    const clips = player.clips
    // prefer this character's own clip (name starts with prefix) over
    // another character's clip on the same imported player
    for (let i = 0; i < clips.length; i++) {
      if (clips[i].name.indexOf(prefix) === 0) return clips[i].name
    }
    for (let i = 0; i < clips.length; i++) {
      if (clips[i].name.indexOf(prefix) >= 0) return clips[i].name
    }
    return null
  }

  private setAnim(player: AnimationPlayer | null, clipPrefix: string): void {
    if (!player) return
    const target = this.findClipName(player, clipPrefix)
    if (!target) return
    const clips = player.clips
    for (let i = 0; i < clips.length; i++) {
      const c = clips[i]
      try {
        c.playbackMode = PlaybackMode.Loop
      } catch (e) { /* default is Loop */ }
      if (c.name !== target) {
        // imported GLB players autoplay every clip; stopClip must be
        // unconditional or all clips blend together and cancel out
        player.stopClip(c.name)
      }
    }
    player.playClip(target)
  }

  private setupCharacterAnimations(): void {
    this.courtyardPlayer = this.findAnimPlayer(this.courtyardTeacherMain)
    this.cafeteriaPlayer = this.findAnimPlayer(this.cafeteriaTeacherMain)
    const seatedNames = [
      "Cafeteria_Student_S1",
      "Cafeteria_Student_S2",
      "Cafeteria_Student_S3",
    ]
    this.seatedPlayers = []
    const seatedTokens: string[] = []
    for (let i = 0; i < seatedNames.length; i++) {
      const main = findInScene(seatedNames[i])
      const p = this.findAnimPlayer(main)
      if (p) {
        this.seatedPlayers.push(p)
        seatedTokens.push(seatedNames[i])
      }
    }
    if (this.courtyardPlayer) this.setAnim(this.courtyardPlayer, "Teacher_Idle")
    if (this.cafeteriaPlayer) this.setAnim(this.cafeteriaPlayer, "CafeTeacher_Idle")
    for (let i = 0; i < this.seatedPlayers.length; i++) {
      this.setAnim(this.seatedPlayers[i], seatedTokens[i])
    }
    const nc = (p: AnimationPlayer | null) =>
      p ? p.clips.length : 0
    this.log(
      "anim players courtyard=" + (this.courtyardPlayer ? "ok" : "missing") +
      " cafeteria=" + (this.cafeteriaPlayer ? "ok" : "missing") +
      " seated=" + this.seatedPlayers.length +
      " clips=" + nc(this.courtyardPlayer) + "/" + nc(this.cafeteriaPlayer),
    )
    for (let i = 0; i < this.seatedPlayers.length; i++) {
      const sp = this.seatedPlayers[i]
      const names: string[] = []
      for (let j = 0; j < sp.clips.length; j++) names.push(sp.clips[j].name)
      const tgt = this.findClipName(sp, seatedTokens[i])
      this.log(
        "seated" + i + " token=" + seatedTokens[i] + " target=" + tgt +
        " playing=" + (tgt ? sp.getClipIsPlaying(tgt) : false) +
        " clips=" + names.join("|"),
      )
    }
  }

  speakHook(text: string): void {
    // Extension point: wire a TTS voice or audio clip here for spoken prompts.
    this.log("TTS hook: " + text)
  }

  interactTeacher(id: string): void {
    this.setAnim(
      id === "courtyard" ? this.courtyardPlayer : this.cafeteriaPlayer,
      id === "courtyard" ? "Teacher_Talk" : "CafeTeacher_Talk",
    )
    if (id === "courtyard") {
      if (this.teacherCardCourtyard) {
        this.teacherCardCourtyard.enabled = true
        this.teacherCardHideAt = this.timeAlive + 6
      }
      this.speakHook(
        "Stand tall, eyes on the flag. Breathe with the halo.",
      )
      this.log("teacher interact courtyard card=shown")
      if (this.mode === "courtyard" && this.anthemState === "idle") {
        this.startAnthem("teacher")
      }
    } else {
      if (this.teacherCardCafeteria) {
        this.teacherCardCafeteria.enabled = true
        this.cafeCardHideAt = this.timeAlive + 6
      }
      this.speakHook(
        "Good appetite! Eat, wipe, then clear your tray.",
      )
      this.log("teacher interact cafeteria card=shown")
    }
  }

  private updateTeacherLife(dt: number): void {
    const t = this.timeAlive
    const ox = Math.sin(t * 0.6) * 0.005
    const oy = Math.sin(t * 0.85 + 1) * 0.0035
    const oz = Math.cos(t * 0.5) * 0.002
    for (let i = 0; i < this.teacherParts.length; i++) {
      const p = this.teacherParts[i]
      p.obj.getTransform().setLocalPosition(
        new vec3(p.base.x + ox, p.base.y + oy, p.base.z + oz),
      )
    }
    if (
      this.teacherCardCourtyard &&
      this.teacherCardCourtyard.enabled &&
      this.teacherCardHideAt > 0 &&
      t >= this.teacherCardHideAt
    ) {
      this.teacherCardCourtyard.enabled = false
      this.teacherCardHideAt = -1
      this.setAnim(this.courtyardPlayer, "Teacher_Idle")
    }
    if (
      this.teacherCardCafeteria &&
      this.teacherCardCafeteria.enabled &&
      this.cafeCardHideAt > 0 &&
      t >= this.cafeCardHideAt
    ) {
      this.teacherCardCafeteria.enabled = false
      this.cafeCardHideAt = -1
      this.setAnim(this.cafeteriaPlayer, "CafeTeacher_Idle")
    }
    const cam = this.getCamera()
    if (cam) {
      const camPos = cam.getTransform().getWorldPosition()
      const fwd = cam
        .getTransform()
        .getWorldRotation()
        .multiplyVec3(new vec3(0, 0, -1))
      const check = (
        main: SceneObject | null,
        headDelta: vec3,
        dwell: number,
        cooldownUntil: number,
        id: string,
      ): number => {
        if (!main) return 0
        const head = main.getTransform().getWorldPosition().add(headDelta)
        const to = head.sub(camPos)
        const dist = to.length
        if (dist > 380 || dist < 1) return 0
        const cos = fwd.dot(to.normalize())
        if (cos < 0.927) return 0
        const nd = dwell + dt
        if (nd >= 1.2 && t >= cooldownUntil) {
          this.interactTeacher(id)
          if (id === "courtyard") this.teacherCooldownUntil = t + 8
          else this.cafeTeacherCooldownUntil = t + 8
          return 0
        }
        return nd
      }
      this.teacherDwell = check(
        this.courtyardHeadAnchor ?? this.courtyardTeacherMain,
        this.courtyardHeadDelta,
        this.teacherDwell,
        this.teacherCooldownUntil,
        "courtyard",
      )
      this.cafeTeacherDwell = check(
        this.cafeteriaHeadAnchor ?? this.cafeteriaTeacherMain,
        this.cafeteriaHeadDelta,
        this.cafeTeacherDwell,
        this.cafeTeacherCooldownUntil,
        "cafeteria",
      )
    }
  }

  startAnthem(source: string): void {
    if (this.anthemState === "running" || this.anthemState === "fadingOut") return
    this.mode = "courtyard"
    this.applyModeVisibility()
    this.anthemState = "running"
    this.progress = 0
    this.fade = 0
    this.lastArcBucket = -1
    this.haloGroup.enabled = true
    this.rebuildArc(0)
    this.applyFade()
    this.log("anthem start via " + source)
  }

  resetAnthem(): void {
    this.anthemState = "idle"
    this.progress = 0
    this.fade = 0
    this.gazeTime = 0
    this.lastArcBucket = -1
    this.rebuildArc(0)
    if (this.haloGroup) this.haloGroup.enabled = false
    this.log("anthem reset")
  }

  cycleModeViaTrigger(): void {
    if (this.mode === "courtyard") {
      this.mode = "kinder"
      this.resetAnthem()
    } else if (this.mode === "kinder") {
      this.mode = "cafeteria"
      this.cafeStep = 0
    } else {
      this.mode = "courtyard"
      this.cafeStep = 0
      this.resetAnthem()
    }
    this.gazeTime = 0
    this.applyModeVisibility()
    this.log("mode=" + this.mode)
  }

  advanceCafeteriaStep(): void {
    if (this.cafeStep < 3) this.cafeStep++
    this.applyCafeteria()
    this.log("cafeteriaStep=" + this.cafeStep)
  }

  onTriggerPressed(padName: string): void {
    this.log("trigger " + padName + " in mode " + this.mode)
    if (this.mode === "courtyard") {
      if (this.anthemState === "running" || this.anthemState === "fadingOut") {
        this.cycleModeViaTrigger()
      } else {
        this.startAnthem("trigger")
      }
    } else if (this.mode === "kinder") {
      this.cycleModeViaTrigger()
    } else {
      if (this.cafeStep < 3) this.advanceCafeteriaStep()
      else this.cycleModeViaTrigger()
    }
  }

  private applyCafeteria(): void {
    const inCafe = this.mode === "cafeteria"
    const showCue = inCafe && this.cafeStep <= 2
    this.cafeteriaCueGroup.enabled = showCue
    for (let i = 0; i < this.chips.length; i++) {
      const chip = this.chips[i]
      if (!chip) continue
      const active = i === this.cafeStep
      const f = active ? 1.18 : 0.92
      const base = CHIP_BASE_SCALE[i]
      chip.getTransform().setLocalScale(new vec3(base.x * f, base.y * f, base.z))
      const mat = this.chipMats[i]
      if (mat) {
        const pass = mat.mainPass as any
        if (active) pass.baseColor = new vec4(1, 0.7, 0.28, 0.85)
        else pass.baseColor = new vec4(0.4, 0.5, 0.72, 0.65)
      }
      const txt = this.chipTexts[i]
      if (txt) txt.enabled = showCue
    }
  }

  private applyModeVisibility(): void {
    this.kinderCueGroup.enabled = this.mode === "kinder"
    this.applyCafeteria()
    if (this.mode !== "courtyard" && this.haloGroup) {
      this.haloGroup.enabled = false
    }
  }

  getMode(): string {
    return this.mode
  }

  getAnthemState(): string {
    return this.anthemState
  }

  getAnthemProgress(): number {
    return this.progress
  }

  getHaloScale(): number {
    return this.pulseScale
  }

  getCafeteriaStep(): number {
    return this.cafeStep
  }

  getFade(): number {
    return this.fade
  }
}
