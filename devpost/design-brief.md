---
status: draft
---

# Design brief: StillPoint

<!-- Filled in by plan-lens from the learner's interview. Use the learner's words. Mark any value they didn't choose as (default). -->

## The one spatial moment
National Anthem in the courtyard (hero moment): she stands still in the student line in front of the Dominican flagpole, and a soft, warm halo ring anchored around the pole breathes slowly in and out while a thin progress arc wrapped around the pole fills until the anthem ends. No pop-ups, words, or menus — her eyes rest on the flagpole, her hands stay down by her sides, and when the anthem finishes the ring fades away quietly so she can walk straight into class.

## Why it belongs on glasses
- Uses: shares your view (she is already looking at the flagpole, board, and tray), draws in the world (calm cues anchored on the real thing in place), leaves your body free (hands free, eyes up)
- Why it's better than the phone or laptop version: a phone or laptop pulls her eyes down and takes her hands away from the task, and she can't hold a phone during the anthem. Teachers can't stand beside her every minute to whisper corrections. Glasses put the cue right on the object she is already supposed to be looking at, with nobody having to nag.

## Product or overlay
- Type: overlay: calm cues respond to the real routine and place (anthem line, classroom step, lunch).
- What the real version would sense: that she is in line facing the flagpole for the anthem, which classroom step is current, and which lunch step she is on.
- Stand-in for the preview: no recognition of real things, places, or people. Inside the virtual 3D school model, walking up to the student line and resting her gaze on the flagpole for about 1.5 seconds auto-starts the halo and arc. One tiny, discreet keyboard/tap trigger (hidden out of sight for her) cycles the three AR modes inside the same school model and advances the cafeteria step, so the demo can be recorded reliably. The three modes are states inside one continuous 3D school, not separate scenes: Courtyard/Anthem (hero) → Kínder classroom → Cafeteria.
- Environment: the full Escuela Prof. Grecia Gerónimo modeled in Blender as one continuous real 3D environment, imported into Lens Studio (.glb/.fbx) with realistic proportions, PBR materials, and proper daylight lighting — no 2D drawings, cartoons, or flat illustrations. Cream-yellow walls (#E8DC9D), sky-blue columns/beams (#73B8D4), open courtyard with the Dominican flagpole and a school bus parked horizontally, a detailed single-story Kínder building with 3 classrooms and a cafeteria, and multi-story primary buildings behind it with unroofed bleachers and a basketball court.

## Where things live
- Where the user is looking during the main task: straight ahead at the flagpole from the student line; at the board/desk in the Kínder classroom; down at her tray/table in the cafeteria.
- Breathing halo and progress arc: wrapped around the flagpole, anchored to the pole. She stands about 4 to 5 meters (13–16 feet) away. Halo center sits about 1.3 to 1.5 meters off the ground (slightly above a young child's eye level of about 1.1–1.2 m, a very soft upward glance of ~5°–10°, never straining to stare up at the top of the flag). Resting diameter about 0.45 to 0.6 meters, pulsing gently by only ±10% (expanding on inhale, softening on exhale) — roughly 6°–8° of her field of view, leaving the courtyard, bus, and buildings clearly visible around it. Sleek, translucent 3D/volumetric glass-like light rings that blend into daylight and scene depth, not flat 2D stickers.
- Kínder classroom cue: one quiet spatial focus cue near the board/desk showing the current step, with a minimal visual progress ring. No extra menus or complex interactions. Sized to read from her desk (default).
- Cafeteria cue: anchored directly over a single tray/table, a clean 3-step visual sequence (Eat → Wipe → Clear tray) with one step highlighted at a time. Compact and world-anchored just above the tray (default).

## Hands and input
- Wearer: no hand action required. Hands stay free and down during the anthem; classroom and cafeteria cues are also hands-free for her.
- Demo operator only: one tiny, discreet keyboard/tap trigger, kept out of her view, to start/reset the anthem moment, cycle Courtyard/Anthem → Kínder classroom → Cafeteria, and advance the cafeteria step.
- No visible targets, prompts, or menus for the wearer.
- Voice: none.

## When things show
- Breathing halo and progress arc: fade in smoothly on their own after ~1.5 seconds of facing the flagpole from the student line; the arc fills from 0% to 100% and both fade away softly on completion, with no fireworks, scores, or text clutter. Arc duration (default: about 20 seconds so it completes inside the video) (default).
- Kínder classroom cue: shows the current step while in classroom mode (default: for the whole classroom mode).
- Cafeteria sequence: the highlighted step shows in cafeteria mode; the discreet trigger advances Eat → Wipe → Clear tray; the cue hides quietly after the final step (default).
- If something needs attention out of view: none — no sounds, arrows, or alerts. Cues stay quiet and out of the way.

## Done criteria
Each one can be checked in Lens Studio's preview.
1. Clean gaze/proximity start at the flagpole: moving the preview camera to the student line (~4–5 m away) and facing the flagpole for ~1.5 seconds smoothly fades in the breathing halo and progress arc around the pole — with no pop-ups, menus, or buttons blocking the view.
2. Comfortable scale and anchored depth: the halo sits at ~1.3–1.5 m high on the pole, looks like a sleek translucent 3D ring blending into daylight (not a flat 2D sticker), stays locked to the flagpole as the camera shifts slightly left/right, and leaves the courtyard, bus, and school buildings clearly visible around it.
3. Calm breathing pulse and quiet completion: the halo pulses gently (±10% scale) while the thin progress arc fills smoothly from 0% to 100%, then fades away softly on completion with no fireworks, scores, or text clutter.
4. Smooth switching via the discreet demo trigger: pressing the discreet trigger cleanly cycles between the three AR modes inside the same 3D school model (Courtyard/Anthem → Kínder classroom → Cafeteria), showing each zone's anchored cue in the right physical spot (near the board/desk in Kínder, directly over the tray/table in the cafeteria).
5. Cafeteria step progression: in Cafeteria mode, the discreet trigger advances the highlighted visual step smoothly through Eat → Wipe → Clear tray, keeping the cue compact, world-anchored, and hands-free.

## Out of scope
- No stickers, points, streaks, scores, fireworks, cluttered floating dashboards, pop-ups, or menus. Calm, focused, and non-clinical.
- No words or text in the hero anthem moment.
- No real-world recognition of places, people, or objects, and no recording, identifying, or following anyone — the demo happens inside the virtual school model.
- No wearer hand gestures, voice control, or pinch targets required.
- No 2D drawings, cartoons, or flat illustrations anywhere; one continuous realistic 3D Blender school model.
- No second hero moment: the anthem gets ~60% of the detail and demo focus; classroom and cafeteria are simple working versions.

## Risks and open questions
- Feel unproven on real glasses: comfort of the gentle upward glance over a full anthem, and whether the preview camera's eye height matches a young child's, can only be judged on the device.
- The gaze/proximity stand-in is preview-only; real recognition of "in line for the anthem" is unproven.
- Assumes the Blender school model is imported at real-world scale (centimeters) with clear anchor spots at the flagpole, board/desk, and one cafeteria tray/table (default).
- Open: confirm permission to model the actual school and show it in the public video/repo, and the real anthem length if the arc should match it exactly.

## Build notes for CLAD
- Build for SPECS so it runs and can be demonstrated in Lens Studio's preview. No SPECS device is available.
- Use Spectacles Interaction Kit (SIK) and UI Kit for all interactions, so they work with the mouse in Interactive Preview and with LEAF.
- Build any stand-in exactly as described above, and keep it obvious in the scene.
- Use real-world scale in centimeters. Keep content inside the user's view during the main task.
- The display is additive: black renders as transparent. Don't rely on black or very dark content to be seen; keep text light and readable from where the user stands.
- Get the basic flow working first, then add detail.
- Write LEAF scenarios for each done criterion, run them in preview, and report which pass. Say which criteria have no test.
- Don't record, identify, or follow people.

## After the build: judge it
This part is for you, after CLAD finishes.

1. **Does it work?** Ask your agent which LEAF tests passed and which done criteria have no test.
2. **Walk around it.** Open the preview in Interactive Preview. Use WASD to move, Q and E to go down and up, and right-drag (or hold Shift) to look around. Clicking acts as a pinch. Stand where a user would and look at the task.
3. **Ask the three questions.**
   - Does it use what I'm looking at?
   - Does it put something in my space, where it belongs?
   - Does it free my hands or let me keep my eyes up?
   - Would it be just as good on a phone? If so, what would make it need the glasses?
4. **Check comfort.**
   - Everything I need is in view while I do the task. Nothing sits at the edges, behind me, or stuck to my face.
   - Every control is within reach of someone standing there.
   - Text reads easily from where I stand. No dark UI disappearing.
   - Things show when needed and get out of the way.
5. **Label what you know.** Write "logic proven" next to anything the tests and preview show working, and "feel unproven" next to anything only real glasses could tell you (comfort over time, real hand tracking, real recognition).
6. **Fix with design notes, not code.** Tell your agent what to change in design terms, for example: "Move the step card 15 cm lower and next to the pan. Make the Next button twice as big. Re-run the tests." If a fix takes under a minute, like nudging a panel, do it yourself in the scene.
7. **Submit.** Record a video under 3 minutes of your Lens in the preview, public on YouTube. Make your repo public with your Lens Studio project and this `devpost/` folder. Details are on the hackathon site: https://learn-specs.devpost.com/resources
