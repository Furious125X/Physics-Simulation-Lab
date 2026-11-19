# Physics and Mathematical Foundations

Physics Simulation Lab is a custom 2D physics simulation engine built with Python and Pygame. Its core engine models circular rigid bodies and combines force integration, rotational dynamics, spring forces, position-based constraints, collision detection, collision response, and sleeping systems.

This document explains the mathematical principles used by the core engine and connects them to the relevant source files. The equations describe the implementation rather than an idealised, fully general physics engine. The simulation uses application-defined world units; it is not calibrated as a complete SI-unit system.

## 1. Rigid-Body Dynamics

Each physical object is represented by a circular rigid body. A body stores its position, linear velocity, angular position, angular velocity, mass, moment of inertia, accumulated force, and accumulated torque.

### 1.1 Mass

The engine calculates a body's mass from its density parameter and circular area:

\[
m = \rho \pi r^2
\]

Where:

- \(m\) is the body's mass.
- \(\rho\) is the simulation density parameter.
- \(r\) is the body's radius.

The density parameter is used by the simulation to determine relative mass. The project does not assign it a calibrated physical unit such as kilograms per cubic metre.

### 1.2 Static bodies and inverse mass

Static bodies represent immovable objects. They are assigned infinite mass and zero inverse mass:

\[
m = \infty, \qquad w = \frac{1}{m} = 0
\]

The engine uses inverse mass, \(w\), when distributing collision and constraint corrections. A static body therefore receives no positional correction from those solvers.

### 1.3 Moment of inertia

For a uniform solid circular disk, the moment of inertia about its centre is:

\[
I = \frac{1}{2}mr^2
\]

The inverse moment of inertia is:

\[
I^{-1} = \frac{1}{I}
\]

The engine stores both values. Static bodies have infinite inertia and zero inverse inertia, so collision impulses cannot rotate them.

**Implementation:** `physics/body.py`

## 2. Force Integration and Motion

The engine accumulates forces acting on each body and uses Newton's second law to calculate acceleration.

### 2.1 Newton's second law

\[
\vec{F} = m\vec{a}
\]

Rearranging:

\[
\vec{a} = \frac{\vec{F}}{m}
\]

The body integrates the total accumulated force to update its linear velocity.

### 2.2 Gravity

The gravitational force applied to a body is:

\[
\vec{F}_g = m\vec{g}
\]

In the current implementation, gravity acts in the positive vertical direction of the screen-coordinate world. The world assigns its gravity setting to each body before force integration.

### 2.3 Linear damping

The engine models linear damping as a force proportional to velocity and mass:

\[
\vec{F}_d = -cm\vec{v}
\]

Where:

- \(c\) is the body's linear damping coefficient.
- \(m\) is mass.
- \(\vec{v}\) is linear velocity.

Dividing by mass gives the corresponding acceleration contribution:

\[
\vec{a}_d = -c\vec{v}
\]

Gravity, damping, spring forces, and other applied forces are accumulated in the body's force vector before the acceleration is calculated.

### 2.4 Semi-implicit Euler integration

The engine uses semi-implicit Euler integration. It first updates velocity using acceleration, then updates position using the new velocity:

\[
\vec{v}_{n+1} = \vec{v}_n + \vec{a}_n\Delta t
\]

\[
\vec{x}_{n+1} = \vec{x}_n + \vec{v}_{n+1}\Delta t
\]

Updating velocity before position distinguishes semi-implicit Euler from explicit Euler integration.

### 2.5 Rotational motion

Torque changes angular velocity in the same way that force changes linear velocity:

\[
\alpha = \frac{\tau}{I}
\]

Where:

- \(\alpha\) is angular acceleration.
- \(\tau\) is torque.
- \(I\) is moment of inertia.

Angular velocity and angle are integrated as:

\[
\omega_{n+1} = \omega_n + \alpha\Delta t
\]

\[
\theta_{n+1} = \theta_n + \omega_{n+1}\Delta t
\]

### 2.6 Force accumulation and cleanup

Forces are accumulated before integration rather than immediately changing velocity. This allows multiple sources—such as gravity, damping, springs, and scene-specific forces—to contribute to the same acceleration calculation.

After the body has completed velocity reconstruction for a substep, the world clears its force and torque accumulators ready for the next substep.

**Implementation:** `physics/body.py` (`integrate_forces`, `integrate_velocity`, `apply_force`, `apply_torque`, and `clear_forces`); `physics/world.py` (`update`)

## 3. Spring Forces

Springs connect two bodies and apply forces according to their displacement from a natural resting length. The implementation follows Hooke's law.

### 3.1 Hooke's law

The signed spring-force magnitude is:

\[
F = k(L-L_0)
\]

Where:

- \(k\) is spring stiffness.
- \(L\) is the current distance between the bodies.
- \(L_0\) is the spring's resting length.

The direction from the first body to the second is:

\[
\hat{n} = \frac{\vec{x}_2-\vec{x}_1}{|\vec{x}_2-\vec{x}_1|}
\]

The force vector is:

\[
\vec{F} = k(L-L_0)\hat{n}
\]

The implementation applies equal and opposite forces:

\[
\vec{F}_1 = \vec{F}, \qquad \vec{F}_2 = -\vec{F}
\]

With this direction convention, a stretched spring pulls its bodies together, while a compressed spring pushes them apart. If the two bodies are at exactly the same position, the spring update returns without calculating a direction.

This spring implementation does not include a separate spring-damping term. Body-level linear damping is handled separately.

**Implementation:** `physics/spring.py`

## 4. Position-Based Constraints and XPBD

Springs apply forces, whereas constraints directly correct body positions to satisfy geometric relationships. The engine includes anchor, distance, and Atwood constraints, with compliance handled using an XPBD-style accumulated multiplier.

### 4.1 Constraint error

A constraint is represented by a function \(C\) of the body positions. A satisfied constraint has:

\[
C = 0
\]

For a distance constraint between two bodies:

\[
C = |\vec{x}_2-\vec{x}_1|-L
\]

Where \(L\) is the required separation. A positive value means the bodies are farther apart than the target distance; a negative value means they are closer together.

### 4.2 Compliance and the accumulated multiplier

Compliance controls how easily a constraint can deform. Zero compliance represents a rigid constraint in this solver. The implementation scales compliance by the square of the substep duration:

\[
\alpha = \frac{c}{\Delta t^2}
\]

Where \(c\) is the constraint's compliance.

The implementation uses the following multiplier update, with its constraint-error and correction directions as defined in the source code:

\[
\Delta\lambda = \frac{C-\alpha\lambda}{w+\alpha}
\]

\[
\lambda \leftarrow \lambda+\Delta\lambda
\]

Here:

- \(C\) is the current constraint error.
- \(\lambda\) is the accumulated multiplier for the current substep.
- \(w\) is the relevant sum of inverse masses.
- \(\alpha\) is timestep-scaled compliance.

The multiplier is accumulated across solver iterations within a substep. Each constraint's `begin_substep()` resets it at the beginning of the next substep; the current implementation does not carry this multiplier forward as a warm start between substeps.

The solver also skips a correction when the absolute constraint error is less than `0.01`.

### 4.3 Distance constraint

A distance constraint maintains a target separation between two bodies:

\[
C = |\vec{x}_2-\vec{x}_1|-L
\]

The unit direction from body 1 to body 2 is:

\[
\hat{n} = \frac{\vec{x}_2-\vec{x}_1}{|\vec{x}_2-\vec{x}_1|}
\]

The implementation distributes positional corrections according to inverse mass:

\[
\Delta\vec{x}_1 = \hat{n}\Delta\lambda w_1
\]

\[
\Delta\vec{x}_2 = -\hat{n}\Delta\lambda w_2
\]

A body with lower mass has a larger inverse mass and therefore receives a larger share of the correction. A static body has zero inverse mass and does not move.

Distance constraints can also have an optional break-force threshold. The implementation estimates the current force from the positive accumulated multiplier:

\[
F_{\text{current}} = \frac{\max(0,\lambda)}{\Delta t^2}
\]

If this value reaches the configured break-force threshold, the constraint is marked as broken and its break position is recorded.

### 4.4 Anchor constraint

An anchor constraint keeps a body at a specified distance from a fixed world-space anchor position \(\vec{a}\):

\[
C = |\vec{x}-\vec{a}|-L
\]

The direction from the anchor to the body is:

\[
\hat{n} = \frac{\vec{x}-\vec{a}}{|\vec{x}-\vec{a}|}
\]

The implementation corrects the body's position using:

\[
\Delta\vec{x} = -\hat{n}\Delta\lambda w
\]

The anchor itself is not a dynamic body, so only the connected body's inverse mass is used.

### 4.5 Atwood constraint

The Atwood constraint represents two bodies connected by a rope passing over a fixed pulley. The sum of the two rope-segment lengths is constrained to remain constant.

\[
C = |\vec{x}_1-\vec{p}| + |\vec{x}_2-\vec{p}| - L
\]

Where:

- \(\vec{p}\) is the fixed pulley position.
- \(L\) is the total rope length.
- \(\vec{x}_1\) and \(\vec{x}_2\) are the body positions.

The unit directions from the pulley to the bodies are:

\[
\hat{n}_1 = \frac{\vec{x}_1-\vec{p}}{|\vec{x}_1-\vec{p}|}, \qquad
\hat{n}_2 = \frac{\vec{x}_2-\vec{p}}{|\vec{x}_2-\vec{p}|}
\]

The implementation corrects both bodies along their respective pulley-to-body directions, weighted by their inverse masses. This preserves the combined rope length approximately through iterative position correction.

**Implementation:** `physics/constraints.py`

## 5. Collision Detection and Resolution

The core collision solver detects and resolves collisions between circular bodies. It also handles contacts between dynamic bodies and a horizontal floor.

### 5.1 Circle overlap test

For two circles with centre positions \(\vec{x}_1\) and \(\vec{x}_2\), the centre distance is:

\[
d = |\vec{x}_2-\vec{x}_1|
\]

The sum of their radii is:

\[
R = r_1+r_2
\]

The circles overlap when:

\[
d < R
\]

The penetration depth is:

\[
\text{overlap} = R-d
\]

When the centres are distinct, the collision normal from body 1 towards body 2 is:

\[
\hat{n} = \frac{\vec{x}_2-\vec{x}_1}{d}
\]

If the centres coincide, the implementation uses the relative velocity to choose a fallback normal; if that relative velocity is also zero, it uses the direction \((1,0)\).

### 5.2 Positional correction

The solver first removes part of the overlap. It uses a small penetration slop and a correction percentage:

\[
\text{correctedOverlap} = \max(\text{overlap}-s,0)
\]

\[
\vec{c} = \hat{n}(\text{correctedOverlap}\cdot\beta)
\]

Where:

- \(s\) is the penetration slop.
- \(\beta\) is the correction percentage.
- \(\vec{c}\) is the positional correction vector.

The current defaults are a slop of `0.01` and a correction percentage of `0.2`. The correction is distributed according to inverse mass, so a lighter body generally moves more than a heavier one. Static bodies receive no correction.

### 5.3 Contact velocity

The velocity at a contact point includes linear and rotational contributions:

\[
\vec{v}_c = \vec{v} + \vec{\omega}\times\vec{r}
\]

In 2D, the rotational contribution for contact vector \(\vec{r}=(r_x,r_y)\) is:

\[
\vec{\omega}\times\vec{r} = (-\omega r_y,\;\omega r_x)
\]

The relative contact velocity is calculated as the second body's contact velocity minus the first body's contact velocity:

\[
\vec{v}_{rel} = \vec{v}_{B,c}-\vec{v}_{A,c}
\]

Its component along the collision normal is:

\[
v_n = \vec{v}_{rel}\cdot\hat{n}
\]

If \(v_n>0\), the bodies are separating, so the solver does not apply a normal collision impulse.

### 5.4 Normal impulse and restitution

For an approaching contact, the normal impulse magnitude is:

\[
j = \frac{-(1+e)v_n}{D_n}
\]

Where \(e\) is the coefficient of restitution and the denominator is:

\[
D_n = w_1+w_2 + (\vec{r}_1\times\hat{n})^2 I_1^{-1}
                    + (\vec{r}_2\times\hat{n})^2 I_2^{-1}
\]

Here \(w_1\) and \(w_2\) are inverse masses, while \(I_1^{-1}\) and \(I_2^{-1}\) are inverse moments of inertia. The cross products account for the rotational effect of an impulse applied away from a body's centre of mass.

The impulse vector is:

\[
\vec{J}=j\hat{n}
\]

The first body receives \(-\vec{J}\) and the second receives \(+\vec{J}\). Applying an impulse at a contact vector also changes angular velocity through the 2D cross product of the contact vector and impulse.

The engine uses the lower restitution value of the two bodies. If the magnitude of the incoming normal velocity is below the world's resting-velocity threshold, restitution is set to zero to reduce small repeated bounces and resting jitter.

### 5.5 Friction

Friction acts along the tangent to the contact surface. The tangential component of relative contact velocity is:

\[
\vec{v}_t = \vec{v}_{rel} - \hat{n}(\vec{v}_{rel}\cdot\hat{n})
\]

If this vector is non-zero, the solver normalizes it to obtain the tangent direction \(\hat{t}\). It then calculates a tangential impulse using the inverse masses and rotational contributions at the contact points.

The engine uses static and dynamic friction coefficients. For body-to-body collisions, each coefficient is the average of the corresponding coefficients of the two bodies. The solver uses the static-friction branch when the required tangential impulse is below the static limit; otherwise, it applies the dynamic-friction branch.

### 5.6 Floor contacts

The world also resolves contacts with a horizontal floor at `floor_y`. The floor normal points upwards in screen coordinates:

\[
\hat{n}=(0,-1)
\]

The solver corrects vertical penetration, calculates contact velocity, and applies normal and tangential impulses. It uses the body's restitution and friction values. The same resting-velocity threshold is used to suppress small floor bounces.

**Implementation:** `physics/world.py` (`check_collisions`, `resolve_collision`, `resolve_floor_contact`, and `sweep_floor_contact`); `physics/body.py` (`get_contact_velocity` and `apply_impulse`)

## 6. Broad-Phase Collision Detection

Testing every possible pair of \(N\) bodies would require up to:

\[
\frac{N(N-1)}{2}
\]

pair tests, which grows quadratically with the number of bodies. The engine uses spatial data structures to reduce the number of candidate pairs that reach the more detailed collision tests.

### 6.1 Spatial hash grid

The `SpatialGrid` divides world space into fixed-size cells. Each body's axis-aligned bounding box is used to determine which cells it occupies. A body is inserted into every cell touched by that bounding box.

During discrete collision detection, the world compares pairs of bodies stored in the same cell. Since a body can occupy multiple cells, the same pair can be encountered more than once; a set of body-identity pairs prevents duplicate tests. Candidate pairs are then checked using the exact circle-overlap test.

The grid reduces unnecessary comparisons when bodies are spatially distributed. Its effectiveness depends on cell size and the distribution and size of the bodies; it does not guarantee constant-time collision detection.

### 6.2 AABB tree

The engine uses a binary AABB tree for continuous collision detection queries. An axis-aligned bounding box is represented as:

\[
AABB=(x_{min},y_{min},x_{max},y_{max})
\]

The tree is built recursively from body bounding boxes. At each internal node, the implementation combines the bounds of its entries, chooses the longest axis, sorts entries by their box centres along that axis, and splits the entries around the median. Leaf nodes store individual bodies; internal nodes store the combined bounds of their descendants.

A query traverses the tree and skips nodes whose bounds do not overlap the query bounds. The tree is rebuilt for each physics substep. Its node pool recycles nodes from the previous tree to reduce repeated node allocation.

**Implementation:** `physics/grid.py`, `physics/aabb_tree.py`, and `physics/world.py`

## 7. Continuous Collision Detection

Discrete collision detection checks for overlap at the current positions. A fast-moving body can, however, pass through another body between two discrete checks. This is known as tunnelling.

Continuous Collision Detection (CCD) examines the bodies' motion over a substep to find possible collisions between their previous and current positions.

### 7.1 Swept AABBs

For a circular body moving from previous position \((x_0,y_0)\) to current position \((x_1,y_1)\), the swept axis-aligned bounding box is:

\[
x_{min}=\min(x_0,x_1)-r
\]

\[
x_{max}=\max(x_0,x_1)+r
\]

\[
y_{min}=\min(y_0,y_1)-r
\]

\[
y_{max}=\max(y_0,y_1)+r
\]

These bounds cover the circle's linear movement over the substep and are inserted into the AABB tree. Overlapping swept bounds provide candidate pairs for the circle sweep test.

### 7.2 Circle sweep test

The sweep test uses relative linear motion. Let the initial relative position be:

\[
\vec{p}=\vec{x}_{1,previous}-\vec{x}_{2,previous}
\]

Let the relative displacement over the substep be:

\[
\vec{v}=\Delta\vec{x}_1-\Delta\vec{x}_2
\]

The combined radius is:

\[
R=r_1+r_2
\]

A contact occurs when the distance between the moving circle centres equals the combined radius:

\[
|\vec{p}+t\vec{v}|^2=R^2
\]

Expanding gives a quadratic equation:

\[
at^2+bt+c=0
\]

Where:

\[
a=\vec{v}\cdot\vec{v}
\]

\[
b=2(\vec{p}\cdot\vec{v})
\]

\[
c=\vec{p}\cdot\vec{p}-R^2
\]

The possible contact times are:

\[
t=\frac{-b\pm\sqrt{b^2-4ac}}{2a}
\]

The implementation selects the earliest valid root in the interval:

\[
0\leq t\leq1
\]

The value of \(t\) represents a fraction of the substep, not a number of seconds. The test returns no contact if the circles already overlap at the beginning of the substep, if there is no relative motion, if they are moving apart without a possible future contact, or if the quadratic has no valid root.

### 7.3 Resolving a time-of-impact contact

When the sweep test finds a valid time of impact, the engine:

1. Moves the bodies to their interpolated positions at the time of impact.
2. Resolves the contact using the collision solver.
3. Calculates the remaining substep duration.
4. Advances non-static bodies through that remaining duration using their updated linear and angular velocities.

Discrete contacts are excluded from the CCD candidate list so the same pair is not resolved through both paths in the same substep. CCD contacts are sorted by their estimated time of impact before resolution.

The sweep test uses linear interpolation between the previous and current centre positions. It is a practical approximation over a substep rather than a general curved-trajectory collision solver.

**Implementation:** `physics/world.py` (`get_swept_aabb`, `sweep_circle_contact`, and `resolve_ccd_contact`); `physics/aabb_tree.py`

## 8. Sleeping and Wake Propagation

Simulating stationary bodies continuously uses computational resources even when their state is unlikely to change. The engine implements sleeping to skip normal integration for bodies that have remained sufficiently still.

### 8.1 Individual body sleeping

A non-static, awake body accumulates sleep time while both its linear and angular velocities remain below their thresholds:

\[
|\vec{v}| < v_{sleep}
\]

\[
|\omega| < \omega_{sleep}
\]

The current default thresholds are:

- Linear speed: `5.0`
- Angular speed: `1.0`
- Required sleep duration: `0.5` seconds

When the body remains below both thresholds for the required duration, it is marked as sleeping and its linear and angular velocities are set to zero. Sleeping and static bodies are skipped by the normal body-integration loop.

### 8.2 Waking bodies

Applying a non-zero force, torque, or impulse wakes a dynamic body. Collision resolution also wakes the bodies involved. The world checks nearby bodies in the spatial grid and can wake neighbours whose circles overlap the affected body.

This helps prevent an impact from leaving a connected or overlapping body inactive when it should respond.

### 8.3 Island sleeping

Bodies can be treated as connected groups, called islands. The current island-building implementation creates links using `DistanceConstraint` endpoints and the current discrete collision contacts. Static bodies are excluded from the island graph.

The world checks every body in an island. If all members satisfy their linear-velocity, angular-velocity, and sleep-duration thresholds, the whole island is put to sleep. Otherwise, the bodies in the island are kept awake.

The current island graph specifically uses distance constraints and discrete collision contacts; it does not automatically connect every possible constraint type.

**Implementation:** `physics/body.py` (`wake` and `update_sleep`); `physics/world.py` (`wake_neighbours`, `build_islands`, and `apply_island_sleep`)

## 9. Numerical Stability and Solver Architecture

The engine combines a fixed timestep, substepping, iterative constraint solving, collision iterations, and velocity reconstruction. These techniques address different sources of numerical error and instability.

### 9.1 Fixed timestep

The main application accumulates elapsed frame time and advances the simulation in fixed increments:

\[
\Delta t=\frac{1}{120}\text{ second}
\]

The physics update frequency is therefore independent of how often the display renders. If the accumulator contains enough time for more than one fixed step, the main loop performs multiple physics updates before drawing the next frame.

### 9.2 Substepping

Each fixed physics update is divided into smaller substeps. The current world default is four substeps:

\[
\Delta t_{sub}=\frac{\Delta t}{4}
\]

Each substep runs the force integration, constraint solving, collision detection and resolution, velocity reconstruction, and sleeping stages. Smaller integration intervals can improve stability and reduce the distance bodies travel between collision checks.

### 9.3 Constraint iterations and batching

The current default is ten constraint iterations per substep. The world shuffles the constraint list and greedily groups constraints into batches that do not share dynamic bodies. This identifies constraints that do not modify the same dynamic body within a batch.

The batches are currently solved sequentially; batching does not mean that the solver executes constraints in parallel. The batches are rebuilt during each constraint iteration.

### 9.4 Collision iterations

The current default is four collision-resolution iterations per substep. The world repeatedly resolves the discrete body contacts found earlier in the substep and checks floor contacts. Repeated correction gives overlapping contacts multiple opportunities to be resolved.

### 9.5 Position-based velocity reconstruction

Constraints and collision resolution directly modify positions. If velocity were left only as the value produced by force integration, those positional corrections would not be represented in the final velocity.

The engine therefore reconstructs velocity from the corrected displacement:

\[
\vec{v}_{reconstructed} = \frac{\vec{x}_{current}-\vec{x}_{previous}}{\Delta t}
\]

Collision impulses also change velocity directly. The body records those changes in `impulse_velocity_delta`, which is added back during velocity reconstruction so that the impulse contribution is not lost.

The implementation reconstructs the horizontal component this way on every update. It reconstructs the vertical component only when the body has not registered a floor contact during the substep, preserving the vertical velocity adjustments made by floor resolution.

After reconstruction, the world clears the body's accumulated force and torque and updates its individual sleep state.

**Implementation:** `main.py` (fixed-timestep accumulator); `physics/world.py` (`update`); `physics/body.py` (`integrate_forces`, `integrate_velocity`, `update_velocity`, and `clear_forces`)

## 10. Source Code Reference

| File | Responsibility |
|---|---|
| `physics/vector.py` | 2D vector mathematics and vector operations |
| `physics/body.py` | Rigid-body properties, force integration, impulses, rotation, and individual sleeping |
| `physics/spring.py` | Spring force calculations |
| `physics/constraints.py` | Anchor, distance, and Atwood constraints |
| `physics/world.py` | Physics update pipeline, constraint batching, collision detection and resolution, CCD, and island sleeping |
| `physics/grid.py` | Spatial hash grid for discrete collision candidate generation |
| `physics/aabb_tree.py` | Binary AABB tree for spatial queries |
| `physics/profiler.py` | Timing measurements for physics stages |
| `physics/body_pool.py` | Reuse of released body objects |

## 11. Scope and Limitations

The explanations above describe the core engine files. Individual scenes may add their own forces, particle behaviours, fluid approximations, field interactions, or other specialised models; those should be documented separately against their scene implementations.

The core collision system described here uses circular bodies and a horizontal floor. The CCD sweep test considers linear motion of circle centres over a substep. The simulation's density, gravity, distance, and time values are application-defined rather than a fully calibrated SI-unit system. Numerical settings such as substep count, iteration counts, correction percentage, and sleep thresholds are configurable implementation choices, not universal physical constants.
