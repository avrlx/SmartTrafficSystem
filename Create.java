# MASTER PROMPT: PROFESSIONAL SMART TRAFFIC LIGHT GUI REDESIGN

Act as a senior Python GUI developer, traffic simulation visualization engineer and professional UI/UX designer.

Redesign the existing SmartTrafficSystem GUI into a beautiful, professional, realistic-looking smart-city traffic management dashboard.

IMPORTANT: The existing simulation, physics, controllers, Q-learning, evaluation system and safety logic are already implemented and tested. Your job is to improve the GUI without breaking the existing project.

## 1. First inspect the entire project

Before changing anything:

- Inspect the existing visualization/dashboard.py.
- Inspect visualization/renderer.py.
- Understand how the two simulations connect to the renderer.
- Identify how vehicles, roads, traffic lights and ambulances are represented.
- Identify existing controls and callbacks.
- Understand how simulation time and vehicle positions are updated.

Do not assume the architecture. Work with the existing implementation.

## 2. Design a professional interface

Create a modern dark-themed interface titled:

SMART TRAFFIC CONTROL CENTER
AI-POWERED TRAFFIC MANAGEMENT SYSTEM

Use:
- Professional dark navy background.
- Modern typography.
- Clean cards and panels.
- Consistent spacing.
- Clear visual hierarchy.
- Professional status indicators.
- Smooth but lightweight animations.

Avoid excessive empty space, oversized grey rectangles and unnecessary decoration.

## 3. Redesign the traffic intersection

This is the most important part.

Create a realistic top-down four-way intersection.

The intersection must include:

- Four clearly visible roads: North, South, East and West.
- Proper asphalt-like road appearance.
- Clearly visible white lane markings.
- Stop lines before the intersection.
- Pedestrian crossings if compatible with the existing simulation scope.
- Direction indicators.
- Clearly defined road boundaries.
- A visible intersection centre.

The road geometry must fit the available screen dimensions.

## 4. Draw vehicles properly

Vehicles must be clearly visible at all times.

Draw realistic top-down vehicle shapes rather than tiny or invisible rectangles.

Requirements:

- Cars should have visible body shapes.
- Vehicles should have distinguishable front and rear.
- Vehicles must face their direction of travel.
- Vehicles must appear at their actual simulation positions.
- Vehicles must move smoothly.
- Vehicles must remain within their respective lanes.
- Vehicles must not overlap visually.
- Ambulances must have a white emergency vehicle body, red markings and a flashing emergency indicator.

IMPORTANT: Never invent vehicle positions or independently simulate movement in the renderer. Read the actual simulation state.

## 5. Add highly visible traffic lights

Display realistic three-light traffic signal heads.

Each signal must have three clearly distinguishable lights:

- RED
- YELLOW
- GREEN

The currently active light must glow brightly.

Inactive lights should appear dim.

Show the current signal state for both NS and EW axes.

Make sure the lights are visible from a normal viewing distance.

Do not rely only on text labels.

## 6. Professional side-by-side comparison

Create two equally sized simulation panels.

LEFT PANEL:
FIXED TIMER

RIGHT PANEL:
LEARNING LIGHT (Q-LEARNING)

Each panel must display:

- Four-way intersection.
- Moving vehicles.
- Signal lights.
- NS queue.
- EW queue.
- Average waiting time.
- Vehicles passed.
- Ambulance status.
- Ambulance delay.

Clearly show which controller currently performs better.

Both simulations must continue receiving identical traffic schedules as in the existing implementation.

## 7. Create a professional top navigation bar

Include:

- Project title.
- Current scenario.
- Simulation status.
- Simulation speed.
- Reset button.

Create attractive navigation tabs for:

1. Live Comparison
2. Learning Curve
3. Evaluation Results

Preserve existing functionality.

## 8. Improve control buttons

Create attractive, properly sized controls:

- Start / Pause
- Reset
- Single Step
- Spawn Ambulance
- x1 Speed
- x5 Speed
- x20 Speed
- Scenario selector

Every button must work with the existing simulation.

Do not create decorative buttons that do nothing.

## 9. Add an AI explanation panel

Display what the Q-learning agent currently observes and chooses.

For example:

CURRENT AI DECISION

NS Queue: 3
EW Queue: 9
Current Green: NS
Selected Action: SWITCH TO EW

Explain the decision in simple language.

Display actual Q-values from the loaded model when available.

Never fabricate Q-values or AI explanations.

## 10. Improve evaluation and learning screens

Learning Curve:
- Display training progress.
- Show average waiting time over episodes.
- Show exploration decay if available.

Evaluation Results:
- Compare Fixed Timer.
- Compare Tuned Timer.
- Compare Smart Rule.
- Compare Smart Rule + Ambulance Override.
- Compare Learning Light.

Use attractive charts and readable result tables.

Read existing saved results instead of generating fake data.

## 11. Technical requirements

These are mandatory:

- Preserve the existing simulation engine.
- Preserve all five controllers.
- Preserve Q-learning and trained model loading.
- Preserve ambulance priority.
- Preserve yellow and all-red safety clearance.
- Preserve the identical traffic schedule between compared simulations.
- Preserve evaluation and CSV functionality.
- The renderer must never modify simulation state.
- The GUI must not control vehicle physics.
- Do not introduce artificial vehicle movement.
- Do not introduce unnecessary dependencies.
- Keep the project working offline.
- Maintain compatibility with the existing Python version and GUI framework.

## 12. Handle missing vehicles and completed schedules

Investigate why vehicles disappear after the scheduled arrivals finish.

Distinguish clearly between:
- No more scheduled arrivals.
- Vehicles still moving.
- Empty traffic simulation.
- Simulation completed.

Do not invent new traffic arrivals unless the existing scenario or an explicit restart mechanism allows it.

Display a useful status when the schedule has finished.

## 13. Testing

After implementation:

Run:

python3 -m unittest discover -s tests -v

All existing tests must pass.

Add renderer tests if necessary to verify:

- Vehicles are drawn at their actual positions.
- Traffic signal states are displayed correctly.
- Ambulances are distinguishable.
- Drawing does not modify simulation state.
- Resizing does not break the layout.

Launch:

python3 -m visualization.dashboard

Manually inspect the dashboard.

Fix visual defects and runtime errors.

## 14. Final deliverables

Complete the redesign rather than providing only suggestions.

At the end, provide:

1. Files changed.
2. New GUI features.
3. Tests executed.
4. Test results.
5. Confirmation that the original simulation logic remains intact.
6. Exact command to launch the redesigned dashboard.
7. Any remaining limitations.

Do not push anything to GitHub.

Do not claim that a test passed unless it was actually executed.

FINAL GOAL:

Transform the existing basic traffic simulation interface into a professional, realistic-looking smart-city traffic management system suitable for a college project exhibition.

Prioritize visibility of vehicles, realistic roads, clearly visible traffic lights and professional presentation.

Complete the work carefully without breaking the existing 75 passing tests.