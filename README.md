# Physics-Simulation-Lab

This passion project is a custom 2D physics simulation engine built from scrtach using only Python and pygame for visulaisation.

Physics Simulation Lab explores basic mechanics, engineering structure simulations,
soft-body mechanics, particle systems, fluid behaviour and electromagnetic
interactions through a variety of interactive simulations.

The project combines a custom rigid-body physics engine, constraint solver,
collision detection system and rendering framework, creating a wide range
of physics demonstrations within a single application.

## Features

### Physics Engine

- Custom 2D rigid-body physics engine.
- Vector mathematics and rotational dynamics.
- Gravity, force integration and damping.
- Springs and constraint-based systems.
- XPBD compliance for flexible constraints.
- Mass-weighted constraint solving.
- Substepping for improved numerical stability.

### Collision Detection and Resolution

- Circle-to-circle collision detection.
- Restitution and friction.
- Rotational collision impulses.
- Static rigid bodies.
- Spatial hash grid for broad-phase collision detection.
- Continuous collision detection (CCD).
- Swept collision tests using a dynamic AABB tree.

### Stability and Performance

- Position-based velocity reconstruction.
- Constraint batching.
- Collision stabilization.
- Body sleeping and wake propagation.
- Island-based sleeping.
- Body pooling and object recycling.
- Physics profiling and benchmark scenes.

### Rendering and Debugging

- Camera with zoom and pan.
- Real-time debug visualizations.
- Collision normals and velocity vectors.
- Force vectors and bounding boxes.
- Sleeping-state visualization.
- Screenshot capture.
- MP4 recording.

### Interactive Tools

- Interactive scene switching.
- Body editor.
- Physics parameter adjustments.
- Scene resetting.
- Frame stepping.
- Performance profiling.


## Demonstrations

Physics Simulation Lab contains demonstrations covering several
areas of physics and engineering.

### Classical Mechanics

| Simulation | Description |
|---|---|
| Spring Demo | Spring forces, gravity and damping |
| Collision Demo | Collisions, restitution and friction |
| Newton's Cradle | Momentum transfer through collisions |
| Rope | Distance-constrained rope systems |
| Simple Pendulum | Gravitational pendulum motion |
| Double Pendulum | Coupled pendulum dynamics |
| Projectile Motion | Projectile trajectories under gravity |
| Inclined Plane | Motion and friction on an inclined surface |
| Atwood Machine | Coupled motion of unequal masses |
| Orbital Mechanics | Gravitational attraction and orbital motion |
| Elastic vs Inelastic | Effects of restitution on collisions |

### Structural Engineering

| Simulation | Description |
|---|---|
| Cloth | Deformable constraint-based cloth |
| Bridge | Structural deformation |
| Truss | Triangular structural systems |
| Suspension Bridge | Suspension-based structural simulation |
| Beam Bending | Deformation under loading |

### Soft Bodies

| Simulation | Description |
|---|---|
| Soft Cube | Deformable particle-based structure |
| Jelly Ball | Deformable spherical structure |
| Soft Bridge | Flexible bridge structure |
| Pressure Simulation | Internal pressure and volume preservation |

### Particles and Fluids

| Simulation | Description |
|---|---|
| Particle Fountain | Continuously emitted particles |
| Water | Particle-based fluid simulation |
| Sand | Granular particle behaviour |
| Smoke | Buoyancy and turbulent particle motion |
| Fire | Particle-based fire effects |

### Advanced Demonstrations

| Simulation | Description |
|---|---|
| Wind | External forces on flexible structures |
| Magnetism | Magnetic attraction and repulsion |
| Electric Fields | Electric forces and field interactions |
| Dominoes | Collision propagation |
| Ragdoll | Articulated rigid-body structures |

### Development and Benchmarking

- Interactive Body Editor
- Body Benchmark
- Collision Benchmark
- Constraint Benchmark


## Physics Engine Architecture

The project is divided into three main components.

### Physics

Responsible for the mathematical and physical simulation.

Includes:
- Vector mathematics.
- Rigid-body dynamics.
- Force and velocity integration.
- Springs and constraints.
- Collision detection and resolution.
- Spatial partitioning.
- Sleeping and performance optimisation.

### Rendering

Responsible for converting the simulated world into visual output.

Includes:
- Body and constraint rendering.
- Camera transformations.
- Debug visualizations.
- Screenshot capture.
- Video recording.

### Scenes

Each demonstration is implemented as an independent scene.

Scenes configure their own physics worlds and can introduce
additional forces, constraints, interactions and simulation rules.

A central scene manager handles scene registration, switching
and resetting.

## Controls

### Scene Selection

Press the corresponding key to switch simulations.

| Key | Scene |
|---|---|
| 1 | Spring Demo |
| 2 | Collision Demo |
| 3 | Newton's Cradle |
| 4 | Rope |
| 5 | Floor Test |
| 6 | Simple Pendulum |
| 7 | Double Pendulum |
| 8 | Projectile Motion |
| 9 | Inclined Plane |
| 0 | Atwood Machine |
| A | Cloth |
| B | Orbital Mechanics |
| C | Elastic vs Inelastic |
| D | Bridge |
| E | Truss |
| F | Suspension |
| G | Beam Bending |
| I | Soft Cube |
| J | Jelly Ball |
| K | Soft Bridge |
| L | Pressure |
| M | Particle Fountain |
| N | Water |
| O | Sand |
| P | Smoke |
| Q | Fire |
| S | Wind |
| T | Magnetism |
| U | Electric Fields |
| V | Dominoes |
| W | Ragdoll |
| X | Body Benchmark |
| Y | Body Editor |
| Z | Collision Benchmark |
| F12 | Constraint Benchmark |

### General Controls

| Key | Action |
|---|---|
| R | Reset current scene |
| H | Toggle current scene help |
| F10 | Toggle all scene help |
| F1 | Toggle debug rendering |
| F2 | Toggle collision grid |
| F3 | Toggle collision normals |
| F4 | Toggle velocity vectors |
| F5 | Toggle force vectors |
| F6 | Toggle bounding boxes |
| F7 | Toggle sleeping visualization |
| F8 | Take screenshot |
| F9 | Start/stop video recording |
| F11 | Toggle physics profiler |
| = | Zoom in |
| - | Zoom out |
| Arrow Keys | Move camera |

Individual scenes may provide additional mouse interactions.

## Installation

### Requirements

- Python
- pip

### Clone the Repository

git clone https://github.com/Furious125X/Physics-Simulation-Lab.git
cd Physics-Simulation-Lab

## Project Structure

### Architecture

The project is split into three layers: the application layer (loop, rendering, camera), the scene framework (scene registry, creation and switching) and the physics engine (`World` and everything it manages).

```mermaid
flowchart TB

    subgraph APPLICATION["APPLICATION LAYER"]
        MAIN["main.py<br/>Main Application Loop"]
        RENDERER["Renderer<br/>Visual Output"]
        CAMERA["Camera<br/>Zoom, Pan and Coordinate Conversion"]
        DISPLAY["Pygame Display Surface"]
    end

    subgraph SCENE["SCENE FRAMEWORK"]
        CONFIG["scene_config.py<br/>Scene Registry Configuration"]
        MANAGER["SceneManager<br/>Scene Creation and Switching"]
        DEFINITION["SceneDefinition<br/>Scene Metadata"]
        ACTIVE["Active Scene<br/>Individual Simulation"]
    end

    subgraph PHYSICS["PHYSICS ENGINE"]
        WORLD["World<br/>Physics Simulation Coordinator"]

        subgraph OBJECTS["PHYSICAL OBJECTS"]
            BODY["Body<br/>Position, Velocity, Mass and Forces"]
            SPRING["Spring<br/>Spring Forces"]
            CONSTRAINT["Constraints<br/>Anchor, Distance and Atwood"]
        end

        subgraph COLLISION["COLLISION SYSTEMS"]
            GRID["SpatialGrid<br/>Discrete Collision Broad Phase"]
            AABB["AABBTree<br/>Continuous Collision Detection"]
        end

        PROFILER["Profiler<br/>Performance Measurements"]
    end

    MAIN -->|"Creates and controls"| RENDERER
    MAIN -->|"Creates and updates"| MANAGER

    RENDERER -->|"Owns"| CAMERA
    RENDERER -->|"Draws onto"| DISPLAY

    MAIN -->|"Passes shared camera"| MANAGER

    CONFIG -->|"Provides scene definitions"| MANAGER
    MANAGER --> DEFINITION
    MANAGER -->|"Creates and switches"| ACTIVE

    ACTIVE -->|"Owns and configures"| WORLD

    WORLD --> BODY
    WORLD --> SPRING
    WORLD --> CONSTRAINT

    WORLD --> GRID
    WORLD --> AABB
    WORLD --> PROFILER

    ACTIVE -->|"Update and draw calls"| WORLD
    WORLD -->|"Drawing requests"| RENDERER

    CAMERA -.->|"Transforms world coordinates"| RENDERER
```

### Components

| Component | Responsibility |
|---|---|
| `main.py` | Application loop, input handling, fixed timestep and display updates |
| `Renderer` | Draws bodies, springs, constraints and debug visualizations |
| `Camera` | Converts world coordinates into screen coordinates and handles zoom/pan |
| `SceneManager` | Creates, switches and resets simulations |
| `SceneDefinition` | Stores scene ID, name, description, shortcut and class |
| `SCENE_CONFIG` | Registry of available simulation scenes |
| `Scene` | Configures an individual simulation |
| `World` | Coordinates the physics simulation |
| `Body` | Represents a rigid body and its physical properties |
| `Spring` | Calculates and applies spring forces |
| `Constraints` | Enforces geometric relationships between bodies |
| `SpatialGrid` | Accelerates discrete collision detection |
| `AABBTree` | Accelerates continuous collision detection |
| `Profiler` | Measures the execution time of physics operations |

### Key relationships

1. `main.py` creates both `Renderer` and `SceneManager`.
2. `Renderer` creates and owns the `Camera`.
3. The same `Camera` object is passed to `SceneManager` and assigned to the created scenes.
4. `SceneManager` reads `SCENE_CONFIG` and creates the active scene.
5. Each active scene creates and manages its own `World`.
6. `World` manages bodies, springs, constraints and collision systems.
7. `World` sends drawing requests to `Renderer`.
8. `Renderer` uses `Camera` to transform positions before drawing onto the Pygame display.

## Physics update pipeline

Physics runs on a fixed timestep. Each frame, elapsed time is added to an accumulator and `World.update` is called once per `FIXED_DT` of accumulated time. Inside `World.update`, every step is split into substeps, and each substep runs the stages below in order.

```mermaid
flowchart TD

    A["main.py<br/>Measure Frame Time"]
    B["Add Frame Time to Accumulator"]
    C{"Accumulator >= FIXED_DT?"}

    A --> B
    B --> C

    C -->|"Yes"| D["SceneManager.update(FIXED_DT)"]
    D --> E["Current Scene.update(dt)"]
    E --> F["World.update(dt)"]

    subgraph WORLD["WORLD UPDATE"]

        G["Calculate Substep Duration<br/>sub_dt = dt / substeps"]

        subgraph SUBSTEPS["REPEAT FOR EACH PHYSICS SUBSTEP"]

            S1["1. Reset Substep State<br/>Reset hit_floor and impulse accumulators"]

            S2["2. Spring Updates<br/>Calculate and apply spring forces"]

            S3["3. Body Integration<br/>Integrate forces and velocity<br/>Skip sleeping and static bodies"]

            S4["4. Floor Sweeping<br/>Check for swept floor contacts"]

            S5["5. Constraint Setup<br/>Reset constraint multipliers"]

            S6["6. Constraint Solving<br/>Repeat for constraint_iterations"]

            S6A["Shuffle Constraints<br/>Build Independent Batches<br/>Solve Constraint Batches<br/>Resolve Floor Contacts"]

            S7["7. Build Spatial Grid"]

            S8["8. Discrete Collision Detection<br/>Find overlapping body pairs"]

            S9["9. Build Swept AABBs"]

            S10["10. Build CCD AABB Tree"]

            S11["11. CCD Queries and Sweep Tests<br/>Find potential time-of-impact contacts"]

            S12["12. Resolve CCD Contacts<br/>Process contacts in time-of-impact order"]

            S13["13. Collision Resolution<br/>Repeat for collision_iterations<br/>Resolve body contacts and floor contacts"]

            S14["14. Velocity Reconstruction<br/>Clear Forces<br/>Update Individual Body Sleep"]

            S15["15. Island Sleeping<br/>Evaluate connected groups of bodies"]

            S16["Alternate Solver Order"]

            S1 --> S2
            S2 --> S3
            S3 --> S4
            S4 --> S5
            S5 --> S6
            S6 --> S6A
            S6A --> S7
            S7 --> S8
            S8 --> S9
            S9 --> S10
            S10 --> S11
            S11 --> S12
            S12 --> S13
            S13 --> S14
            S14 --> S15
            S15 --> S16

        end

        G --> S1

        S16 --> SUBEND{"More Substeps?"}
        SUBEND -->|"Yes"| S1
        SUBEND -->|"No"| H["Finish Physics Update<br/>Complete Profiler Sample"]

    end

    F --> G
    H --> I["Subtract FIXED_DT from Accumulator"]

    I --> C

    C -->|"No"| J["Render Current Scene<br/>Bodies, Springs and Constraints"]

    J --> K["Render Debug Visualizations"]
    K --> L["Render UI and Camera Output"]
    L --> M["pygame.display.flip()"]

    M --> A
```

### Stage descriptions

| Stage | What happens |
|---|---|
| Fixed timestep | Main loop accumulates elapsed time and updates physics using a fixed timestep |
| Spring updates | Springs calculate forces and apply them to connected bodies |
| Body integration | Gravity, forces and damping affect body motion |
| Floor sweeping | Checks whether bodies have crossed the floor between positions |
| Constraint setup | Resets accumulated constraint multipliers |
| Constraint solving | Iteratively solves constraints using independent batches |
| Spatial grid | Builds the broad-phase structure for discrete collisions |
| Discrete collision detection | Identifies overlapping circle pairs |
| Swept AABBs | Calculates bounding boxes covering each body's movement |
| CCD tree | Builds the AABB tree for swept collision queries |
| CCD queries | Finds potential collisions and calculates time of impact |
| CCD resolution | Resolves continuous collision contacts |
| Collision resolution | Iteratively resolves discrete body collisions and floor contacts |
| Velocity reconstruction | Reconstructs velocity from corrected positions |
| Force cleanup | Clears accumulated forces after integration |
| Body sleeping | Updates individual body sleeping states |
| Island sleeping | Identifies connected groups and puts entire stable groups to sleep |
| Solver order | Alternates solver traversal order between substeps |


## Screenshots

### Newton's Cradle

![Newton's Cradle](screenshots/screenshot_0000.png)

### Bridge Simulation

![Bridge Simulation](screenshots/screenshot_0001.png)

### Fire Simulation

![Fire Simulation](screenshots/screenshot_0002.png)


## Visual Demonstrations

### Classical Mechanics

#### Newton's Cradle

![Newton's Cradle](docs/assets/gifs/newtons_cradle.gif)

### Engineering

#### Bridge Simulation

![Bridge Simulation](docs/assets/gifs/bridge.gif)

### Soft Body Physics

#### Jelly Ball

![Jelly Ball](docs/assets/gifs/jelly_ball.gif)

### Particles and Fluids

#### Fire Simulation

![Water Simulation](docs/assets/gifs/fire.gif)

### Advanced Physics

#### Dummy Scene

![fire](docs/assets/gifs/dummy.gif)


## Latest Release

**Physics Simulation Lab v1.0.0**

The first release of the project.

[View Release]https://github.com/Furious125X/Physics-Simulation-Lab/releases#release-v1.0.0