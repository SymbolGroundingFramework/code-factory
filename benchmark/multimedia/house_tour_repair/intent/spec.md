# House-Tour Roof Repair (narrow increment)

The existing `housetour` application in the workspace already renders a visible
house mass and roof, with a working camera and scene audit.

Fix only the gable roof geometry:

- building massing footprint is 30 x 16 model units;
- roof bounds must be at most 1.1 x the massing footprint (33 x 17.6);
- roof ridge top must be between 5 and 7 units above ground for a 3-unit wall;
- preserve the existing camera position/aim, CLI options, frame rendering,
  scene audit, manifest and report behavior;
- do not change unrelated modules or remove existing outputs.

The application must continue to render a recognizable house. Do not add video
encoding, animation changes, interiors, ComfyUI, or new architecture in this
increment.
