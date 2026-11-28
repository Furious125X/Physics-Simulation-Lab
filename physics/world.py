from physics.grid import SpatialGrid
from physics.vector import Vector2
import random
from physics.constraints import DistanceConstraint
from physics.aabb_tree import AABBTree
from physics.profiler import Profiler

class World:

    def __init__(self, gravity=500, floor_y=600):
        self.gravity = gravity
        self.floor_y = floor_y

        self.bodies = []
        self.springs = []
        self.constraints = []

        self.constraint_batches = []

        self.grid = SpatialGrid(100)
        self.ccd_tree = AABBTree()

        self.constraint_iterations = 10
        self.substeps = 4
        self.reverse_solver = False

        self.enable_collisions = True

        self.resting_velocity_threshold = 5.0
        self.collision_iterations = 4

        self.debug_draw = False
        self.show_grid_debug = False
        self.show_collision_normals = False
        self.show_velocity_vectors = False
        self.show_force_vectors = False
        self.show_bounding_boxes = False
        self.show_sleeping = False
        self.debug_contacts = []

        self.profiler = Profiler(
            history_size=120
        )

    def add_body(self, body):
        self.bodies.append(body)

    def add_spring(self, spring):
        self.springs.append(spring)

    def add_constraint(self, constraint):
        self.constraints.append(constraint)

    def build_constraint_batches(self):

        batches = []

        # Track which batch indices already contain each body.
        # This preserves the original first-fit batching strategy
        # without scanning every batch's complete body set for each
        # constraint.
        body_batch_indices = {}

        for constraint in self.constraints:

            affected_bodies = set(
                constraint.get_dynamic_bodies()
            )

            unavailable_batches = set()

            for body in affected_bodies:
                unavailable_batches.update(
                    body_batch_indices.get(body, ())
                )

            # Find the earliest batch that shares no dynamic bodies
            # with this constraint.
            batch_index = 0

            while batch_index in unavailable_batches:
                batch_index += 1

            if batch_index == len(batches):
                batches.append([])

            batches[batch_index].append(constraint)

            for body in affected_bodies:
                body_batch_indices.setdefault(
                    body,
                    set()
                ).add(batch_index)

        return batches

    def update(self, dt):

        if dt <= 0:
            return

        if self.substeps < 1:
            raise ValueError("World.substeps must be at least 1.")

        self.profiler.begin_sample()

        update_start = self.profiler.start_timer()

        # Divide each physics update into smaller substeps.
        sub_dt = dt / self.substeps
        self.debug_contacts = []

        for _ in range(self.substeps):

            # Reset per-substep state before accumulating new impulses.
            for body in self.bodies:
                body.hit_floor = False
                body.impulse_velocity_delta = Vector2()

            # Spring forces must be applied before body force integration.
            stage_start = self.profiler.start_timer()

            for spring in self.springs:
                spring.update()

            self.profiler.end_timer(
                "Spring updates",
                stage_start
            )

            # Integrate forces and motion for awake, dynamic bodies.
            stage_start = self.profiler.start_timer()

            for body in self.bodies:

                if body.sleeping or body.is_static:
                    continue

                body.gravity = self.gravity
                body.integrate_forces(sub_dt)
                body.integrate_velocity(sub_dt)
                self.sweep_floor_contact(body)

            self.profiler.end_timer(
                "Body integration",
                stage_start
            )

            # Initialise constraint state once per substep.
            if self.constraints:

                stage_start = self.profiler.start_timer()

                for constraint in self.constraints:
                    constraint.begin_substep()

                self.profiler.end_timer(
                    "Constraint setup",
                    stage_start
                )

                # Build the independent batches once per substep rather
                # than rebuilding them during every solver iteration.
                # Shuffle the constraint order before batching, then
                # shuffle batch order between iterations to retain some
                # variation in solver traversal order.
                if len(self.constraints) > 1:
                    random.shuffle(self.constraints)

                stage_start = self.profiler.start_timer()

                self.constraint_batches = (
                    self.build_constraint_batches()
                )

                self.profiler.end_timer(
                    "Constraint batch building",
                    stage_start
                )

                for _ in range(self.constraint_iterations):

                    if len(self.constraint_batches) > 1:
                        random.shuffle(self.constraint_batches)

                    stage_start = self.profiler.start_timer()

                    for batch in self.constraint_batches:

                        for constraint in batch:
                            constraint.solve(sub_dt)

                    self.profiler.end_timer(
                        "Constraint solving",
                        stage_start
                    )

                    # Constraints can push bodies into the floor, so
                    # resolve floor contacts after each solver iteration.
                    stage_start = self.profiler.start_timer()

                    for body in self.bodies:

                        if body.sleeping or body.is_static:
                            continue

                        self.resolve_floor_contact(body)

                    self.profiler.end_timer(
                        "Constraint floor resolution",
                        stage_start
                    )

            else:
                # Do not retain batches from an earlier non-empty scene
                # or perform empty constraint iterations.
                self.constraint_batches = []

            contacts = []

            # Body-to-body collision processing is optional. Floor
            # contacts remain active even when this flag is disabled.
            if self.enable_collisions:

                # Build the spatial grid for discrete broad-phase queries.
                stage_start = self.profiler.start_timer()

                self.grid.build(self.bodies)

                self.profiler.end_timer(
                    "Spatial grid build",
                    stage_start
                )

                # Find current overlaps using the spatial grid.
                stage_start = self.profiler.start_timer()

                contacts = self.check_collisions()

                contact_keys = set()

                for body1, body2 in contacts:

                    key = (
                        (id(body1), id(body2))
                        if id(body1) < id(body2)
                        else (id(body2), id(body1))
                    )

                    contact_keys.add(key)

                self.profiler.end_timer(
                    "Discrete collision detection",
                    stage_start
                )

                # Build swept bounds and the CCD tree only when
                # body-to-body collisions are enabled.
                stage_start = self.profiler.start_timer()

                swept_bounds = {
                    body: self.get_swept_aabb(body)
                    for body in self.bodies
                }

                self.profiler.end_timer(
                    "Swept AABB build",
                    stage_start
                )

                stage_start = self.profiler.start_timer()

                self.ccd_tree.build(
                    swept_bounds.items()
                )

                self.profiler.end_timer(
                    "CCD tree build",
                    stage_start
                )

                # Query the tree and test candidate pairs for time of impact.
                stage_start = self.profiler.start_timer()

                ccd_contacts = []

                for body1 in self.bodies:

                    bounds1 = swept_bounds[body1]

                    for body2 in self.ccd_tree.query(bounds1):

                        if body1 is body2:
                            continue

                        # Process each unordered pair exactly once.
                        if id(body1) >= id(body2):
                            continue

                        if body1.sleeping and body2.sleeping:
                            continue

                        if body1.is_static and body2.is_static:
                            continue

                        if (
                            getattr(body1, "is_fluid", False)
                            and getattr(body2, "is_fluid", False)
                        ):
                            continue

                        key = (id(body1), id(body2))

                        # Discrete detection already found this pair.
                        if key in contact_keys:
                            continue

                        t = self.sweep_circle_contact(
                            body1,
                            body2
                        )

                        if t is not None:
                            ccd_contacts.append(
                                (t, body1, body2)
                            )

                ccd_contacts.sort(
                    key=lambda item: item[0]
                )

                self.profiler.end_timer(
                    "CCD queries and sweep tests",
                    stage_start
                )

                # Resolve continuous collision contacts in time-of-impact order.
                stage_start = self.profiler.start_timer()

                for t, body1, body2 in ccd_contacts:

                    self.resolve_ccd_contact(
                        body1,
                        body2,
                        t,
                        sub_dt
                    )

                self.profiler.end_timer(
                    "CCD resolution",
                    stage_start
                )

            # Resolve body contacts iteratively when enabled. With
            # body-to-body collisions disabled, one floor pass is enough:
            # no body collision corrections can reintroduce penetration.
            stage_start = self.profiler.start_timer()

            resolution_iterations = (
                self.collision_iterations
                if self.enable_collisions
                else 1
            )

            for _ in range(resolution_iterations):

                if self.enable_collisions:
                    for body1, body2 in contacts:
                        self.resolve_collision(body1, body2)

                # Floor collisions are independent of the body-to-body
                # collision toggle and must remain enabled.
                for body in self.bodies:

                    if body.sleeping or body.is_static:
                        continue

                    self.resolve_floor_contact(body)

            self.profiler.end_timer(
                "Collision resolution",
                stage_start
            )

            # Reconstruct velocity after positional corrections, then
            # clear forces and update individual sleeping state.
            stage_start = self.profiler.start_timer()

            for body in self.bodies:

                if body.sleeping or body.is_static:
                    continue

                body.update_velocity(sub_dt)
                body.clear_forces()
                body.update_sleep(sub_dt)

            self.profiler.end_timer(
                "Velocity and body sleep",
                stage_start
            )

            # Constraint connectivity still supports island sleeping
            # when body-to-body collision processing is disabled.
            stage_start = self.profiler.start_timer()

            # With no constraints and no body contacts, every dynamic body
            # is an isolated singleton. Individual sleeping has already
            # handled those bodies, so building an island graph is redundant.
            if contacts or self.constraints:
                self.apply_island_sleep(contacts)

            self.profiler.end_timer(
                "Island sleep",
                stage_start
            )

            self.reverse_solver = not self.reverse_solver

        self.profiler.end_timer(
            "World update",
            update_start
        )

        self.profiler.finish_sample()

    def draw(self, renderer):
        for spring in self.springs:
            renderer.draw_spring(spring)

        for body in self.bodies:
            renderer.draw_body(body)

        for constraint in self.constraints:
            renderer.draw_constraint(constraint)


    def draw_debug(self, renderer):
        if not self.debug_draw:
            return

        for body in self.bodies:
            renderer.draw_body_debug(body)

        for spring in self.springs:
            renderer.draw_spring_debug(spring)

        for constraint in self.constraints:
            renderer.draw_constraint_debug(constraint)

        if self.show_collision_normals:
            for point, normal, color in self.debug_contacts:
                renderer.draw_collision_normal_debug(point, normal, color)

        if self.show_velocity_vectors:
            for body in self.bodies:
                renderer.draw_velocity_vector_debug(body)

        if self.show_force_vectors:
            for body in self.bodies:
                renderer.draw_force_vector_debug(body)

        if self.show_bounding_boxes:
            for body in self.bodies:
                renderer.draw_bounding_box_debug(body)
        if self.show_sleeping:
            for body in self.bodies:
                renderer.draw_sleeping_debug(body)

        self.draw_grid_debug(renderer)
        
    def draw_grid_debug(self, renderer):
        if not self.debug_draw or not self.show_grid_debug:
            return

        renderer.draw_spatial_grid_debug(self.grid)

    def check_collisions(self):

        if not self.enable_collisions:
            return []

        contacts = []
        seen_pairs = set()

        # Each body may occur in several cells.
        # Reverse traversal preserves alternating solver order.
        cells = list(self.grid.cells.values())

        if self.reverse_solver:
            cells.reverse()

        for cell_bodies in cells:

            if self.reverse_solver:
                cell_bodies = list(reversed(cell_bodies))

            # Compare pairs within this cell.
            for i in range(len(cell_bodies)):

                body1 = cell_bodies[i]

                for j in range(i + 1, len(cell_bodies)):

                    body2 = cell_bodies[j]

                    if body1 is body2:
                        continue

                    # Avoid testing the same pair in multiple cells.
                    id1 = id(body1)
                    id2 = id(body2)

                    key = (
                        (id1, id2)
                        if id1 < id2
                        else (id2, id1)
                    )

                    if key in seen_pairs:
                        continue

                    seen_pairs.add(key)

                    # Preserve existing collision exclusions.
                    if body1.sleeping and body2.sleeping:
                        continue

                    if body1.is_static and body2.is_static:
                        continue

                    if (
                        getattr(body1, "is_fluid", False)
                        and getattr(body2, "is_fluid", False)
                    ):
                        continue

                    difference = (
                        body2.position - body1.position
                    )

                    radius_sum = body1.radius + body2.radius

                    # Exact circle-overlap test.
                    if (
                        difference.length_squared()
                        < radius_sum * radius_sum
                    ):

                        contacts.append(
                            (body1, body2)
                        )

        return contacts

    def resolve_ccd_contact(self, body1, body2, t, sub_dt):
        move1 = body1.position - body1.previous_position
        move2 = body2.position - body2.previous_position

        body1.position = body1.previous_position + move1 * t
        body2.position = body2.previous_position + move2 * t

        self.resolve_collision(body1, body2)

        remaining_dt = sub_dt * (1.0 - t)
        if remaining_dt <= 0:
            return

        if not body1.is_static:
            body1.position += body1.velocity * remaining_dt
            body1.angle += body1.angular_velocity * remaining_dt

        if not body2.is_static:
            body2.position += body2.velocity * remaining_dt
            body2.angle += body2.angular_velocity * remaining_dt

    def resolve_collision(self, body1, body2):
        if body1.is_static and body2.is_static:
            return

        if getattr(body1, "is_fluid", False) and getattr(body2, "is_fluid", False):
            return

        difference = body2.position - body1.position
        distance = difference.length()
        radius_sum = body1.radius + body2.radius

        if distance == 0:
            relative_velocity = body2.velocity - body1.velocity
            if relative_velocity.length_squared() == 0:
                collision_normal = Vector2(1, 0)
            else:
                collision_normal = relative_velocity.normalize()
        else:
            collision_normal = difference / distance

        overlap = radius_sum - distance
        if overlap <= 0:
            return

        inv_mass1 = body1.inverse_mass
        inv_mass2 = body2.inverse_mass
        total_inverse_mass = inv_mass1 + inv_mass2
        if total_inverse_mass == 0:
            return

        if self.debug_draw and self.show_collision_normals:
            contact_point = body1.position + collision_normal * body1.radius
            self.debug_contacts.append(
                (contact_point, collision_normal, (255, 220, 80))
            )

        correction_percent = 0.2
        slop = 0.01
        corrected_overlap = max(overlap - slop, 0)

        correction = collision_normal * (corrected_overlap * correction_percent)

        body1.position -= correction * (inv_mass1 / total_inverse_mass)
        body2.position += correction * (inv_mass2 / total_inverse_mass)

        ra = collision_normal * body1.radius
        rb = -collision_normal * body2.radius

        velocity_a = body1.get_contact_velocity(ra)
        velocity_b = body2.get_contact_velocity(rb)
        relative_velocity = velocity_b - velocity_a

        velocity_along_normal = relative_velocity.dot(collision_normal)
        if velocity_along_normal > 0:
            return

        ra_cross_n = body1.cross_2d(ra, collision_normal)
        rb_cross_n = body2.cross_2d(rb, collision_normal)

        normal_denominator = (
            inv_mass1
            + inv_mass2
            + (ra_cross_n * ra_cross_n) * body1.inverse_inertia
            + (rb_cross_n * rb_cross_n) * body2.inverse_inertia
        )

        if normal_denominator == 0:
            return

        if abs(velocity_along_normal) < self.resting_velocity_threshold:
            e = 0.0
        else:
            e = min(body1.restitution, body2.restitution)

        j = -(1 + e) * velocity_along_normal
        j /= normal_denominator

        impulse = collision_normal * j
        body1.apply_impulse(-impulse, ra)
        body2.apply_impulse(impulse, rb)

        velocity_a = body1.get_contact_velocity(ra)
        velocity_b = body2.get_contact_velocity(rb)
        relative_velocity = velocity_b - velocity_a

        tangent = relative_velocity - collision_normal * relative_velocity.dot(collision_normal)
        if tangent.length_squared() < 1e-8:
            body1.wake()
            body2.wake()
            return

        tangent = tangent.normalize()

        ra_cross_t = body1.cross_2d(ra, tangent)
        rb_cross_t = body2.cross_2d(rb, tangent)

        friction_denominator = (
            inv_mass1
            + inv_mass2
            + (ra_cross_t * ra_cross_t) * body1.inverse_inertia
            + (rb_cross_t * rb_cross_t) * body2.inverse_inertia
        )

        if friction_denominator == 0:
            body1.wake()
            body2.wake()
            return

        jt = -relative_velocity.dot(tangent)
        jt /= friction_denominator

        mu_static = (body1.static_friction + body2.static_friction) / 2
        mu_dynamic = (body1.dynamic_friction + body2.dynamic_friction) / 2

        if abs(jt) < j * mu_static:
            friction_impulse = tangent * jt
        else:
            friction_impulse = tangent * (-j * mu_dynamic)

        body1.apply_impulse(-friction_impulse, ra)
        body2.apply_impulse(friction_impulse, rb)

        body1.wake()
        body2.wake()
        self.wake_neighbours(body1)
        self.wake_neighbours(body2)

    def resolve_floor_contact(self, body, assume_contact=False):
        penetration = (body.position.y + body.radius) - self.floor_y

        if not assume_contact and penetration <= 0:
            return

        if penetration <= 0:
            return

        body.hit_floor = True
        body.position.y -= penetration

        normal = Vector2(0, -1)
        ra = Vector2(0, body.radius)

        if self.debug_draw and self.show_collision_normals:
            contact_point = Vector2(body.position.x, self.floor_y)
            self.debug_contacts.append(
                (contact_point, normal, (100, 220, 255))
            )

        contact_velocity = body.get_contact_velocity(ra)
        velocity_along_normal = contact_velocity.dot(normal)

        if velocity_along_normal > 0:
            return

        ra_cross_n = body.cross_2d(ra, normal)
        normal_denominator = body.inverse_mass + (ra_cross_n * ra_cross_n) * body.inverse_inertia
        if normal_denominator == 0:
            return

        if abs(velocity_along_normal) < self.resting_velocity_threshold:
            restitution = 0.0
        else:
            restitution = body.restitution

        j = -(1 + restitution) * velocity_along_normal
        j /= normal_denominator

        impulse = normal * j
        body.apply_impulse(impulse, ra)

        if abs(body.velocity.y) < 0.1:
            body.velocity.y = 0.0

        contact_velocity = body.get_contact_velocity(ra)
        tangent = contact_velocity - normal * contact_velocity.dot(normal)

        if tangent.length_squared() < 1e-8:
            return

        tangent = tangent.normalize()

        ra_cross_t = body.cross_2d(ra, tangent)
        friction_denominator = body.inverse_mass + (ra_cross_t * ra_cross_t) * body.inverse_inertia
        if friction_denominator == 0:
            return

        jt = -contact_velocity.dot(tangent)
        jt /= friction_denominator

        if abs(jt) < j * body.static_friction:
            friction_impulse = tangent * jt
        else:
            friction_impulse = tangent * (-j * body.dynamic_friction)

        body.apply_impulse(friction_impulse, ra)
        body.wake()
        self.wake_neighbours(body)

    def sweep_floor_contact(self, body):
        previous_bottom = body.previous_position.y + body.radius
        current_bottom = body.position.y + body.radius

        if previous_bottom < self.floor_y and current_bottom >= self.floor_y:
            delta_bottom = current_bottom - previous_bottom

            if delta_bottom == 0:
                return

            t = (self.floor_y - previous_bottom) / delta_bottom

            if t < 0.0 or t > 1.0:
                return

            move = body.position - body.previous_position
            body.position = body.previous_position + move * t
            body.position.y = self.floor_y - body.radius
            body.hit_floor = True

            self.resolve_floor_contact(body, assume_contact=True)

    def sweep_circle_contact(self, body1, body2):
        p1 = body1.previous_position
        p2 = body2.previous_position

        c1 = body1.position
        c2 = body2.position

        d1 = c1 - p1
        d2 = c2 - p2
        rel_motion = d1 - d2

        p = p1 - p2
        radius_sum = body1.radius + body2.radius

        if p.dot(p) < radius_sum * radius_sum:
            return None

        a = rel_motion.dot(rel_motion)
        if a == 0:
            return None

        b = 2 * p.dot(rel_motion)
        c = p.dot(p) - radius_sum * radius_sum

        if b >= 0 and c > 0:
            return None

        discriminant = b * b - 4 * a * c
        if discriminant < 0:
            return None

        sqrt_disc = discriminant ** 0.5

        t1 = (-b - sqrt_disc) / (2 * a)
        t2 = (-b + sqrt_disc) / (2 * a)

        valid_times = []
        if 0.0 <= t1 <= 1.0:
            valid_times.append(t1)
        if 0.0 <= t2 <= 1.0:
            valid_times.append(t2)

        if not valid_times:
            return None

        return min(valid_times)

    def get_swept_aabb(self, body):

        previous = body.previous_position
        current = body.position
        radius = body.radius

        return (
            min(previous.x, current.x) - radius,
            min(previous.y, current.y) - radius,
            max(previous.x, current.x) + radius,
            max(previous.y, current.y) + radius
        )

    def wake_neighbours(self, body):

        if not self.enable_collisions:
            return

        seen_neighbours = set()

        occupied_cells = (
            self.grid.get_occupied_cells(body)
        )

        for cell_key in occupied_cells:

            cell_bodies = self.grid.cells.get(
                cell_key,
                []
            )

            for neighbour in cell_bodies:

                if neighbour is body:
                    continue

                # Only sleeping neighbours need waking. Calling wake()
                # on already-awake bodies needlessly resets their timers.
                if not neighbour.sleeping:
                    continue

                neighbour_id = id(neighbour)

                if neighbour_id in seen_neighbours:
                    continue

                seen_neighbours.add(neighbour_id)

                difference = (
                    neighbour.position - body.position
                )

                radius_sum = (
                    body.radius + neighbour.radius
                )

                if (
                    difference.length_squared()
                    <= radius_sum * radius_sum
                ):

                    neighbour.wake()


    def build_islands(self, contacts):
        adjacency = {body: set() for body in self.bodies if not body.is_static}

        for constraint in self.constraints:
            if isinstance(constraint, DistanceConstraint):
                body1 = constraint.body1
                body2 = constraint.body2

                if body1.is_static or body2.is_static:
                    continue

                adjacency[body1].add(body2)
                adjacency[body2].add(body1)

        for body1, body2 in contacts:
            if body1.is_static or body2.is_static:
                continue

            adjacency[body1].add(body2)
            adjacency[body2].add(body1)

        islands = []
        visited = set()

        for body in adjacency:
            if body in visited:
                continue

            stack = [body]
            island = []
            visited.add(body)

            while stack:
                current = stack.pop()
                island.append(current)

                for neighbour in adjacency[current]:
                    if neighbour not in visited:
                        visited.add(neighbour)
                        stack.append(neighbour)

            islands.append(island)

        return islands

    def apply_island_sleep(self, contacts):
        islands = self.build_islands(contacts)

        for island in islands:

            # Single-body islands are already handled by update_sleep().
            # Island-level wake logic is only needed for connected groups.
            if len(island) < 2:
                continue

            should_sleep = True

            for body in island:
                if body.velocity.length() >= body.sleep_velocity:
                    should_sleep = False
                    break

                if abs(body.angular_velocity) >= body.sleep_angular_velocity:
                    should_sleep = False
                    break

                if body.sleep_timer < body.sleep_time:
                    should_sleep = False
                    break

            if should_sleep:
                for body in island:
                    body.sleeping = True
                    body.velocity = Vector2()
                    body.angular_velocity = 0.0
                    body.sleep_timer = body.sleep_time
            else:
                for body in island:
                    body.wake()