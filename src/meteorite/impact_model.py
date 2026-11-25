"""Impact model described by Collins G. S., Melosh H. J. and Marcus R. A. in 2005 paper"""

import numpy as np


class ImpactModel:
    """Model that calculates effects of a meteorite impact with Earth.

    It calculates the impact velocity of a meteorite while hitting the Earth's surface,
    thermal radiation (1st, 2nd and 3rd degree burns) radii and crater dimensions.

    Class attributes:
    -----------------
        TARGET_DENSITY: int
            Density of the target rock in kg/m^3.
        EARTH_GRAVITY: float
            Surface gravity in m/s^2.

    Attributes:
    -----------
        projectile_diameter: float
            Impactor diameter in m.
        projectile_density: float
            Impactor density in kg/m^3.
        velocity: float
            Entry velocity in km/s.
        impact_angle: float
            Impact angle in degrees from horizontal.
    """

    TARGET_DENSITY = 2500
    EARTH_GRAVITY = 9.81

    def __init__(
        self,
        projectile_diameter: float,
        projectile_density: float,
        velocity: float,
        impact_angle: float,
    ) -> None:
        """Initialize the model.

        Args:
        -----
        projectile_diameter: float
            Impactor diameter in m.
        projectile_density: float
            Impactor density in kg/m^3.
        velocity: float
            Entry velocity in km/s.
        impact_angle: float
            Impact angle in degrees from horizontal.
        """
        self.projectile_diameter = projectile_diameter
        self.projectile_density = projectile_density
        self.velocity = velocity
        self.impact_angle = impact_angle

    def calc_impact_velocity(self) -> tuple[float, float | None]:
        """Model the passage of the impactor through the atmosphere.

        Args:
        -----
            projectile_diameter: float
                Impactor diameter in m.
            projectile_density: float
                Impactor density in kg/m^3.
            velocity: float
                Velocity at the top of the atmosphere in km/s.
            impact_angle: float
                Angle to the horizontal in degrees (0 < angle <= 90).

        Returns:
        --------
            impact_velocity, burst_altitude: tuple[float, float | None]
                The velocity at the surface in m/s, and the airburst altitude in m or None if the object reaches the ground.
        """
        L_0 = self.projectile_diameter
        rho_i = self.projectile_density
        v_0 = self.velocity * 1000
        theta = self.impact_angle * (np.pi / 180)

        H = 8000
        C_D = 2
        g = ImpactModel.EARTH_GRAVITY

        rho_0 = 1
        rho = lambda z: rho_0 * np.exp(-z / H)

        v = lambda z: v_0 * np.exp(
            -(3 * rho(z) * C_D * H) / (4 * rho_i * L_0 * float(np.sin(theta)))
        )
        v_terminal = lambda L: np.sqrt(4 * rho_i * L * g / (3 * C_D * rho_0))

        v_surface = v(0)
        v_i = max(v_surface, v_terminal(L_0))
        burst_altitude = None

        Y = 10 ** (2.107 + 0.0624 * np.sqrt(rho_i))
        I_f = (
            4.07 * (C_D * H * Y) / (rho_i * L_0 * v_surface**2 * float(np.sin(theta)))
        )

        if I_f < 1:
            z_star = -H * (
                np.log(Y / (rho_0 * v_surface**2))
                + 1.308
                - 0.314 * I_f
                - 1.303 * np.sqrt(1 - I_f)
            )

            if z_star > 0:
                l = L_0 * float(np.sin(theta)) * np.sqrt(rho_i / (C_D * rho(z_star)))
                f_p = 7

                z_burst = z_star - 2 * H * np.log(
                    1 + (l / (2 * H)) * np.sqrt(f_p**2 - 1)
                )

                u = (z_star - max(z_burst, 0)) / H
                k = (2 * H / l) ** 2
                integral = (
                    H
                    * L_0**2
                    * (
                        (1 + k) * (np.exp(u) - 1)
                        + k / 2 * (np.exp(2 * u) - 1)
                        - 4 * k / 3 * (np.exp(1.5 * u) - 1)
                    )
                )

                v_z_star = v(z_star)
                v_end = v_z_star * np.exp(
                    -3
                    / 4
                    * (C_D * rho(z_star))
                    / (rho_i * L_0**3 * float(np.sin(theta)))
                    * integral
                )

                if z_burst > 0:
                    burst_altitude = z_burst
                    v_i = max(v_end, v_terminal(L_0 / 2))
                else:
                    v_i = max(v_end, v_terminal(L_0))

        return v_i, burst_altitude

    def calc_thermal_radiation(self, impact_velocity: float) -> list[float]:
        """Find the radii of the thermal burn zones around the fireball.

        Args:
        -----
            projectile_diameter: float
                Impactor diameter in m.
            projectile_density: float
                Impactor density in kg/m^3.
            impact_velocity: float
                Velocity at the surface in m/s.

        Returns:
        --------
            radii : list[float]
                The radii in m of the 1st, 2nd and 3rd degree burn zones.
        """
        r_list = []
        L_0 = self.projectile_diameter
        rho_i = self.projectile_density

        if impact_velocity < 15000:
            return r_list

        eta = 3 * 10 ** (-3)
        E = np.pi / 12 * rho_i * L_0**3 * impact_velocity**2
        E_in_Mt = E * 2.39005736137667e-16

        R_f = 0.002 * E ** (1 / 3)
        R_E = 6378 * 10**3

        h = lambda r: (1 - np.cos(r / R_E)) * R_E
        delta = lambda r: np.arccos(h(r) / R_f)

        f = lambda r: (2 / np.pi) * (
            delta(r) - ((h(r) / R_f) * float(np.sin(delta(r))))
        )
        phi = lambda r: (eta * E) / (2 * np.pi * r**2)
        f_times_phi = lambda r: f(r) * phi(r)

        first_dg_burn = 0.13 * 10**6 * (E_in_Mt ** (1 / 6))
        second_dg_burn = 0.25 * 10**6 * (E_in_Mt ** (1 / 6))
        third_dg_burn = 0.42 * 10**6 * (E_in_Mt ** (1 / 6))

        r_max = 2 * R_E * np.arcsin(np.sqrt(min(R_f / (2 * R_E), 1)))

        def radius_for(threshold: float) -> float:
            """Return the distance in m at which the exposure equals the threshold."""
            low, high = 1.0, r_max

            if low >= high or f_times_phi(low) < threshold:
                return 0.0

            for _ in range(100):
                mid = (low + high) / 2

                if f_times_phi(mid) >= threshold:
                    low = mid
                else:
                    high = mid

            return low

        radii = [radius_for(t) for t in (first_dg_burn, second_dg_burn, third_dg_burn)]

        return radii

    def calc_crater_dimensions(
        self, impact_velocity: float
    ) -> tuple[list[float], list[int]]:
        """Estimate the size of the final crater.

        Args:
        -----
            projectile_diameter: float
                Impactor diameter in m.
            projectile_density: float
                Impactor density in kg/m^3.
            impact_velocity: float
                Velocity at the surface in m/s.
            impact_angle: float
                Angle to the horizontal in degrees.

        Returns:
        --------
            radii, depths: tuple[list[float], list[int]]
                Radii holds the radii in m of three concentric circles. Depths holds the depths mesured at the rims.
        """
        rho_t = ImpactModel.TARGET_DENSITY
        g = ImpactModel.EARTH_GRAVITY
        theta = np.radians(self.impact_angle)
        D_c = 3200

        D_tc = (
            1.161
            * (self.projectile_density / rho_t) ** (1 / 3)
            * self.projectile_diameter**0.78
            * impact_velocity**0.44
            * g**-0.22
            * np.sin(theta) ** (1 / 3)
        )

        if D_tc < 2560:
            D_fr = 1.25 * D_tc
            d_tc = D_tc / (2 * np.sqrt(2))
            h_fr = 0.07 * D_tc**4 / D_fr**3
            V_br = 0.032 * D_fr**3
            t_br = 2.8 * V_br * (d_tc + h_fr) / (d_tc * D_fr**2)
            max_depth = d_tc + h_fr - t_br
        else:
            D_fr = 1.17 * D_tc**1.13 / D_c**0.13
            max_depth = 1000 * 0.294 * (D_fr / 1000) ** 0.301

        radius = D_fr / 2
        crater_radius = [radius, radius * 0.66, radius * 0.33]

        crater_depths = [
            int(max_depth),
            int(max_depth * (1 - 0.33**2)),
            int(max_depth * (1 - 0.66**2)),
        ]

        return crater_radius, crater_depths
