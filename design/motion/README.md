# Ontaix V2 — The motion between the model and the process view

`model-to-process.html` is one page with nothing to install: open it in a browser. It plays once
by itself, from the model to the process view, then the two positions of the switch in its
toolbar, Model and Process, play it in both directions.

It is the reference for requirement FR-PRO-10 (decision D-158) and for UX specification
sections 2.1 and 8.2:

- it is one canvas: the concepts of the process travel to their place with the same shape and
  the same size, and what is not the selected process leaves;
- each line then grows in the order of the process: its states, its steps, what stands under
  each step, then the triggers and the deviations;
- the header, the panel and the toolbar change at the click; the process, the selection and
  the inspector stay;
- the travel of a cell lasts 1.3 seconds, the motion of Arrange in Ontaix v1
  (`apps/studio/src/canvas/physics.ts`);
- with the Animations switch of the organization off, or the device setting "reduce motion",
  the change is immediate: the page shows it when the device asks for reduced motion.

The page is built from two screens of `design/screens/`: `N114-Model.png` and
`N99-Process-map.png`. It shows the motion and nothing else: no control on it works but the
switch.
