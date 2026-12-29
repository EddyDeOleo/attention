require('LensStudio:InternetModule');
import { scenariosIndex } from "Leaf.lspkg/Scenarios/decorator/ScenarioIndexDecorator"
import { ScenarioMetadata } from "Leaf.lspkg/Scenarios/scenario/ScenarioMetadata"
import { Criterion1GazeStart } from "./Criterion1GazeStart"
import { Criterion2AnchoredScale } from "./Criterion2AnchoredScale"
import { Criterion3BreathComplete } from "./Criterion3BreathComplete"
import { Criterion4ModeCycle } from "./Criterion4ModeCycle"
import { Criterion4IkPadTrigger } from "./Criterion4IkPadTrigger"
import { Criterion5CafeteriaSteps } from "./Criterion5CafeteriaSteps"
import { Criterion6TeacherInteract } from "./Criterion6TeacherInteract"

@component
export class LeafIndex extends BaseScriptComponent {
  @scenariosIndex
  static scenariosIndex: ScenarioMetadata[] = [
    {
      id: "stillpoint-c1-gaze-start",
      typename: Criterion1GazeStart.getTypeName(),
    },
    {
      id: "stillpoint-c2-anchored-scale",
      typename: Criterion2AnchoredScale.getTypeName(),
    },
    {
      id: "stillpoint-c3-breath-complete",
      typename: Criterion3BreathComplete.getTypeName(),
    },
    {
      id: "stillpoint-c4-mode-cycle",
      typename: Criterion4ModeCycle.getTypeName(),
    },
    {
      id: "stillpoint-c4-ik-pad-trigger",
      typename: Criterion4IkPadTrigger.getTypeName(),
    },
    {
      id: "stillpoint-c5-cafeteria-steps",
      typename: Criterion5CafeteriaSteps.getTypeName(),
    },
    {
      id: "stillpoint-c6-teacher-interact",
      typename: Criterion6TeacherInteract.getTypeName(),
    },
  ]
}
