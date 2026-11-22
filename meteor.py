"""Meteor - a map-based simulator of asteroid impact effects."""

from typing import Any

import numpy as np
import customtkinter
from tkinter import Event, messagebox
from tkintermapview import TkinterMapView

from pyproj import CRS, Transformer
from shapely.geometry import Point
from shapely.ops import transform


customtkinter.set_default_color_theme("blue")


class App(customtkinter.CTk):
    """Main window of the Meteor impact simulator.

    The left panel holds the impactor parameters, the display-mode, map-style
    and appearance controls and the legend. The right panel holds the address
    search, interactive map and a clear button. Impacts are dropped with the map's
    right-click menu.

    Class attributes:
    -----------------
        APP_NAME: str
            Window title.
        WIDTH: int
            Initial and minimum window width in pixels.
        HEIGHT: int
            Initial and minimum window height in pixels.
        COLORS_THERMAL: list[str]
            Colours of the 1st, 2nd and 3rd degree burn zones.
        COLORS_CRATER: list[str]
            Colours of the crater circles.
        TARGET_DENSITY: int
            Density of the target rock in kg/m^3.
        EARTH_GRAVITY: float
            Surface gravity in m/s^2.
        ERROR_COLOR: str
            Border colour of an invalid input field.
        INPUT_RULES: dict[str, tuple[str, str, float, float, bool]]
            Validation rules per input key, as (label, unit,
            lower bound, upper bound, lower bound inclusive).

    Attributes:
    -----------
        projectile_diameter: list[float]
            Validated impactor diameter in m. Holds one
            value, or is empty while the field is empty or invalid.
        projectile_density: list[float]
            Validated impactor density in kg/m^3 (same rules).
        velocity: list[float]
            Validated entry velocity in km/s (same rules).
        impact_angle: list[float]
            Validated impact angle in degrees from horizontal
            (same rules).
        coords: list[tuple[float, float]]
            (latitude, longitude) of every dropped impact.
        thermal_radius: list[list[float]]
            Per impact, the burn radii in m for 1st, 2nd and 3rd
            degree burns; empty if no thermal radiation.
        crater_radius: list[list[float]]
            Per impact, the radii in m of the three crater circles
            (100 %, 66 % and 33 % of the crater radius); empty for airbursts.
        crater_depth: list[list[int]]
            Per impact, the three depth values in m shown in the
            legend; empty for airbursts.
        burst_altitude: list[float | None]
            Per impact, the airburst altitude in m, or None if the
            object reached the ground.
    """
    APP_NAME = "Meteor"
    WIDTH = 800
    HEIGHT = 500
    COLORS_THERMAL = ["yellow", "orange", "red"]
    COLORS_CRATER = ["#FFC26F", "#C38154", "#884A39"]

    TARGET_DENSITY = 2500
    EARTH_GRAVITY = 9.81
    ERROR_COLOR = "#D32F2F"

    INPUT_RULES = {
        "diameter": ("Object diameter", "m", 0, 1e6, False),
        "density": ("Object density", "kg/m^3", 100, 2e4, True),
        "velocity": ("Entry velocity", "km/s", 11, 72, True),
        "angle": ("Impact angle", "degrees", 0, 90, False),
    }

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        """Build the window, all widgets and the map.

        The map starts centred on Wroclaw at zoom 10, using the
        OpenStreetMap tiles, the light appearance and the crater-size mode.

        Args:
        -----
            *args: Any
                Positional arguments passed to customtkinter.CTk.
            **kwargs: Any
                Keyword arguments passed to customtkinter.CTk.
        """
        super().__init__(*args, **kwargs)

        self.title(App.APP_NAME)
        self.geometry(str(App.WIDTH) + "x" + str(App.HEIGHT))
        self.minsize(App.WIDTH, App.HEIGHT)

        self.protocol("WM_DELETE_WINDOW", self.on_closing)
        self.bind("<Command-q>", self.on_closing)
        self.createcommand("tk::mac::Quit", self.on_closing)

        self.projectile_diameter = []
        self.projectile_density = []
        self.velocity = []
        self.impact_angle = []

        self.coords = []
        self.thermal_radius = []
        self.crater_radius = []
        self.crater_depth = []
        self.burst_altitude = []

        # ============ create two CTkFrames ============

        self.grid_columnconfigure(0, weight=0)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.frame_left = customtkinter.CTkFrame(
            master=self, width=150, corner_radius=0, fg_color=None
        )
        self.frame_left.grid(row=0, column=0, padx=0, pady=0, sticky="nsew")

        self.frame_right = customtkinter.CTkFrame(master=self, corner_radius=0)
        self.frame_right.grid(row=0, column=1, rowspan=1, pady=0, padx=0, sticky="nsew")

        # ============ frame_left ============

        self.frame_left.grid_rowconfigure(4, weight=1)
        self.frame_left.grid_rowconfigure(10, weight=1)

        self.appearance_mode_label = customtkinter.CTkLabel(
            self.frame_left, text="Object diameter:", anchor="w"
        )
        self.appearance_mode_label.grid(row=0, column=0, sticky="w", padx=(20, 5), pady=(62, 5))
        self.entry_diameter = customtkinter.CTkEntry(
            master=self.frame_left, placeholder_text="m"
        )
        self.entry_diameter.grid(
            row=0, column=1, sticky="w", padx=(5, 20), pady=(62, 5)
        )
        self.entry_diameter.bind("<KeyRelease>", self.diameter_event)

        self.appearance_mode_label = customtkinter.CTkLabel(
            self.frame_left, text="Object density:", anchor="w"
        )
        self.appearance_mode_label.grid(row=1, column=0, sticky="w", padx=(20, 5), pady=5)
        self.entry_density = customtkinter.CTkEntry(
            master=self.frame_left, placeholder_text="kg/m^3"
        )
        self.entry_density.grid(row=1, column=1, sticky="w", padx=(5, 20), pady=5)
        self.entry_density.bind("<KeyRelease>", self.density_event)

        self.appearance_mode_label = customtkinter.CTkLabel(
            self.frame_left, text="Entry velocity:", anchor="w"
        )
        self.appearance_mode_label.grid(row=2, column=0, sticky="w", padx=(20, 5), pady=5)
        self.entry_velocity = customtkinter.CTkEntry(
            master=self.frame_left, placeholder_text="km/s (11-72)"
        )
        self.entry_velocity.grid(row=2, column=1, sticky="w", padx=(5, 20), pady=5)
        self.entry_velocity.bind("<KeyRelease>", self.velocity_event)

        self.appearance_mode_label = customtkinter.CTkLabel(
            self.frame_left, text="Impact angle:", anchor="w"
        )
        self.appearance_mode_label.grid(row=3, column=0, sticky="w", padx=(20, 5), pady=5)
        self.entry_angle = customtkinter.CTkEntry(
            master=self.frame_left, placeholder_text="(in degrees)"
        )
        self.entry_angle.grid(row=3, column=1, sticky="w", padx=(5, 20), pady=5)
        self.entry_angle.bind("<KeyRelease>", self.angle_event)

        self.show_mode_label = customtkinter.CTkLabel(
            self.frame_left, text="Show:", anchor="w"
        )
        self.show_mode_label.grid(row=5, column=0, padx=(20, 5), pady=(12, 2))
        self.show_mode_optionemenu = customtkinter.CTkOptionMenu(
            self.frame_left,
            values=["Crater size", "Thermal effects"],
            command=self.change_show_mode,
        )
        self.show_mode_optionemenu.grid(row=5, column=1, padx=(5, 20), pady=(12, 2))

        self.legend_title = customtkinter.CTkLabel(
            self.frame_left, text="Depth:", anchor="e"
        )
        self.legend_title.grid(row=6, column=0, padx=(20, 0), pady=(0, 2))

        self.legend_color1 = customtkinter.CTkLabel(
            self.frame_left, text=f"∎", text_color=App.COLORS_CRATER[2], anchor="e"
        )
        self.legend_color1.grid(row=7, column=0, padx=(20, 0), pady=(0, 2))

        self.legend_color2 = customtkinter.CTkLabel(
            self.frame_left, text=f"∎", text_color=App.COLORS_CRATER[1], anchor="e"
        )
        self.legend_color2.grid(row=8, column=0, padx=(20, 0), pady=(0, 2))

        self.legend_color3 = customtkinter.CTkLabel(
            self.frame_left, text=f"∎", text_color=App.COLORS_CRATER[0], anchor="e"
        )
        self.legend_color3.grid(row=9, column=0, padx=(20, 0), pady=(0, 2))

        self.legend_value1 = customtkinter.CTkLabel(
            self.frame_left, text="", anchor="w"
        )
        self.legend_value1.grid(row=7, column=1, padx=0, pady=(0, 2))

        self.legend_value2 = customtkinter.CTkLabel(
            self.frame_left, text="", anchor="w"
        )
        self.legend_value2.grid(row=8, column=1, padx=0, pady=(0, 2))

        self.legend_value3 = customtkinter.CTkLabel(
            self.frame_left, text="", anchor="w"
        )
        self.legend_value3.grid(row=9, column=1, padx=0, pady=(0, 2))

        self.map_label = customtkinter.CTkLabel(
            self.frame_left, text="Map style:", anchor="w"
        )
        self.map_label.grid(row=11, column=0, padx=(20, 5), pady=12)
        self.map_option_menu = customtkinter.CTkOptionMenu(
            self.frame_left,
            values=["OpenStreetMap", "Google map", "Google satellite"],
            command=self.change_map,
        )
        self.map_option_menu.grid(row=11, column=1, padx=(5, 20), pady=12)

        self.appearance_mode_label = customtkinter.CTkLabel(
            self.frame_left, text="Appearance:", anchor="w"
        )
        self.appearance_mode_label.grid(row=12, column=0, padx=(20, 5), pady=12)
        self.appearance_mode_optionemenu = customtkinter.CTkOptionMenu(
            self.frame_left,
            values=["Light", "Dark", "System"],
            command=self.change_appearance_mode,
        )
        self.appearance_mode_optionemenu.grid(row=12, column=1, padx=(5, 20), pady=12)

        # ============ frame_right ============

        self.frame_right.grid_columnconfigure(0, weight=3)
        self.frame_right.grid_columnconfigure(1, weight=0)
        self.frame_right.grid_columnconfigure(2, weight=1)
        self.frame_right.grid_columnconfigure(3, weight=0)
        self.frame_right.grid_rowconfigure(1, weight=1)
        self.frame_right.grid_rowconfigure(0, weight=0)

        self.map_widget = TkinterMapView(self.frame_right, corner_radius=0)
        self.map_widget.set_user_agent("meteor/1.0")
        self.map_widget.grid(
            row=1,
            rowspan=1,
            column=0,
            columnspan=4,
            sticky="nswe",
            padx=(0, 0),
            pady=(0, 0),
        )
        self.map_widget.add_right_click_menu_command(
            label="Drop meteor", command=self.drop_meteor, pass_coords=True
        )

        self.entry_search = customtkinter.CTkEntry(
            master=self.frame_right, placeholder_text="enter an address"
        )
        self.entry_search.grid(row=0, column=0, sticky="we", padx=(12, 0), pady=12)
        self.entry_search.bind("<Return>", self.search_event)

        self.search_button = customtkinter.CTkButton(
            master=self.frame_right, text="Search", width=90, command=self.search_event
        )
        self.search_button.grid(row=0, column=1, sticky="w", padx=(12, 0), pady=12)

        self.clear_button = customtkinter.CTkButton(
            master=self.frame_right,
            text="Clear map",
            width=90,
            command=self.clear_event,
        )
        self.clear_button.grid(row=0, column=3, sticky="w", padx=(12, 20), pady=12)

        # Set default values
        self.default_border_color = self.entry_diameter.cget("border_color")
        self.map_widget.set_position(51.1089776, 17.0326689)
        self.map_widget.set_zoom(10)
        self.map_option_menu.set("OpenStreetMap")
        self.appearance_mode_optionemenu.set("Light")
        self.show_mode_optionemenu.set("Crater size")

    def search_event(self, event: Event | None = None) -> None:
        """Centre the map on the address typed into the search box.

        Args:
        -----
            event: Event | None = None
                Tk event when triggered by the Return key, None when triggered by the Search button.
        """
        self.map_widget.set_address(self.entry_search.get())

    def clear_event(self, event: Event | None = None) -> None:
        """Remove all dropped impacts from the map and reset the legend.

        Args:
        -----
            event: Event | None = None
                Unused; accepted so the method can be used as an event handler or button command.
        """
        self.coords.clear()

        self.crater_radius.clear()
        self.thermal_radius.clear()
        self.crater_depth.clear()
        self.burst_altitude.clear()

        self.map_widget.delete_all_polygon()
        self.clear_legend_values()

    def change_appearance_mode(self, new_appearance_mode: str) -> None:
        """Switch the colour theme of the application.

        Args:
        -----
            new_appearance_mode: str
                "Light", "Dark" or "System".
        """
        customtkinter.set_appearance_mode(new_appearance_mode)

    def change_map(self, new_map: str) -> None:
        """Switch the map tile server.

        Args:
        -----
            new_map: str
                "OpenStreetMap", "Google map" or "Google satellite".
        """
        if new_map == "OpenStreetMap":
            self.map_widget.set_tile_server(
                "https://tile.openstreetmap.org/{z}/{x}/{y}.png"
            )
        elif new_map == "Google map":
            self.map_widget.set_tile_server(
                "https://mt0.google.com/vt/lyrs=m&hl=en&x={x}&y={y}&z={z}&s=Ga",
                max_zoom=22,
            )
        elif new_map == "Google satellite":
            self.map_widget.set_tile_server(
                "https://mt0.google.com/vt/lyrs=s&hl=en&x={x}&y={y}&z={z}&s=Ga",
                max_zoom=22,
            )

    def change_show_mode(self, new_show_mode: str) -> None:
        """Switch what is drawn on the map.

        Args:
        -----
            new_show_mode: str
                "Crater size" or "Thermal effects".
        """
        coords = self.coords
        self.map_widget.delete_all_polygon()
        self.change_legend(new_show_mode)

        if new_show_mode == "Crater size":
            for index, radius_list in enumerate(self.crater_radius):
                self.draw_circles(coords[index], radius_list, App.COLORS_CRATER)

        elif new_show_mode == "Thermal effects":
            for index, radius_list in enumerate(self.thermal_radius):
                self.draw_circles(coords[index], radius_list, App.COLORS_THERMAL)

    def change_legend(self, new_show_mode: str) -> None:
        """Update the legend title, colours and values for a display mode.
        The legend always describes the most recently dropped impact.

        Args:
        -----
            new_show_mode: str
                "Crater size" or "Thermal effects".
        """
        self.clear_legend_values()

        if new_show_mode == "Crater size":
            self.legend_title.configure(text="Depth:")

            self.legend_color1.configure(text_color=App.COLORS_CRATER[2])
            self.legend_color2.configure(text_color=App.COLORS_CRATER[1])
            self.legend_color3.configure(text_color=App.COLORS_CRATER[0])
            
            if self.crater_depth:
                if self.burst_altitude[-1] is not None:
                    self.legend_value1.configure(text=f"none\n(airburst at {self.burst_altitude[-1] / 1000:.1f} km altitude)")
                    self.legend_value2.configure(text=f"none\n(airburst at {self.burst_altitude[-1] / 1000:.1f} km altitude)")
                    self.legend_value3.configure(text=f"none\n(airburst at {self.burst_altitude[-1] / 1000:.1f} km altitude)")
                else:
                    max_depth, depth_inner, depth_middle = self.crater_depth[-1]
                    self.legend_value1.configure(text=f"from {max_depth} m to {depth_inner} m")
                    self.legend_value2.configure(text=f"from {depth_inner} m to {depth_middle} m")
                    self.legend_value3.configure(text=f"from {depth_middle} m to 0 m")

        elif new_show_mode == "Thermal effects":
            self.legend_title.configure(text="Burns:")

            self.legend_color1.configure(text_color=App.COLORS_THERMAL[2])
            self.legend_color2.configure(text_color=App.COLORS_THERMAL[1])
            self.legend_color3.configure(text_color=App.COLORS_THERMAL[0])

            if self.thermal_radius:
                if self.burst_altitude[-1] is not None:
                    self.legend_value1.configure(text=f"3rd degree: not calculated\n(airburst at {self.burst_altitude[-1] / 1000:.1f} km altitude)")
                    self.legend_value2.configure(text=f"2nd degree: not calculated\n(airburst at {self.burst_altitude[-1] / 1000:.1f} km altitude)")
                    self.legend_value3.configure(text=f"1st degree: not calculated\n(airburst at {self.burst_altitude[-1] / 1000:.1f} km altitude)")
                elif self.thermal_radius[-1]:
                    r1, r2, r3 = self.thermal_radius[-1]
                    first_dg_radius = round(r1 / 1000, 2)
                    second_dg_radius = round(r2 / 1000, 2)
                    third_dg_radius = round(r3 / 1000, 2)

                    self.legend_value1.configure(text=f"3rd degree: {third_dg_radius} km")
                    self.legend_value2.configure(text=f"2nd degree: {second_dg_radius} km")
                    self.legend_value3.configure(text=f"1st degree: {first_dg_radius} km")
                else:
                    self.legend_value1.configure(text="3rd degree: none (v < 15 km/s)")
                    self.legend_value2.configure(text="2nd degree: none (v < 15 km/s)")
                    self.legend_value3.configure(text="1st degree: none (v < 15 km/s)")

    def clear_legend_values(self) -> None:
        """Blank the three legend value labels."""
        self.legend_value1.configure(text=f"")
        self.legend_value2.configure(text=f"")
        self.legend_value3.configure(text=f"")

    def on_closing(self, event: Event | int = 0) -> None:
        """Close the application window.

        Args:
        -----
            event: Event | int = 0
                Unused; accepted so the method can be bound to the window
                close protocol, the Command-Q shortcut and the macOS quit command.
        """
        self.destroy()

    def start(self) -> None:
        """Run the Tk main loop until the window is closed."""
        self.mainloop()

    def drop_meteor(self, coords: tuple[float, float]) -> None:
        """Simulate an impact at a map position and draw its effects.

        Args:
        -----
            coords: tuple[float, float]
                (latitude, longitude) of the impact point, as passed by the map's right-click menu.
        """
        errors = self.validate_inputs()
        if errors:
            messagebox.showwarning("Invalid input", "\n".join(errors))
            return

        show_mode = self.show_mode_optionemenu.get()

        projectile_diameter = self.projectile_diameter[0]
        projectile_density = self.projectile_density[0]
        velocity = self.velocity[0]
        impact_angle = self.impact_angle[0]

        with np.errstate(all="ignore"):
            impact_velocity, burst_altitude = self.calc_impact_velocity(
                projectile_diameter, projectile_density, velocity, impact_angle
            )

            if burst_altitude is None:
                crater_list, crater_depths = self.calc_crater_dimensions(
                    projectile_diameter, projectile_density, impact_velocity, impact_angle
                )

                thermal_list = self.calc_thermal_radiation(
                    projectile_diameter, projectile_density, impact_velocity
                )
            else:
                crater_list, crater_depths, thermal_list = [], [], []

        results = [impact_velocity, *crater_list, *crater_depths, *thermal_list]
        if not np.all(np.isfinite(results)) or (crater_list and crater_list[0] <= 0):
            messagebox.showerror(
                "Calculation error",
                "Could not calculate the effects for the given parameters.",
            )
            return

        self.coords.append(coords)
        self.crater_radius.append(crater_list)
        self.crater_depth.append(crater_depths)
        self.thermal_radius.append(thermal_list)
        self.burst_altitude.append(burst_altitude)

        self.change_legend(show_mode)

        if show_mode == "Crater size":
            self.draw_circles(coords, crater_list, App.COLORS_CRATER)
        elif show_mode == "Thermal effects":
            self.draw_circles(coords, thermal_list, App.COLORS_THERMAL)

    def draw_circles(
        self,
        coords: tuple[float, float],
        radii: list[float],
        colors: list[str],
    ) -> None:
        """Draw concentric circles around an impact point.

        Args:
        -----
            coords: tuple[float, float]
                (latitude, longitude) of the centre.
            radii: list[float]
                Circle radii in m.
            colors: list[str]
                Fill and outline colour of each circle.
        """
        for radius, color in zip(radii, colors):
            if radius > 0:
                self.add_circle(coords, radius, color, color)

    def add_circle(
        self,
        coords: tuple[float, float],
        radius: float,
        fill_color: str,
        outline_color: str,
    ) -> None:
        """Add a circle of a given ground radius to the map as a polygon.

        Args:
        -----
            coords: tuple[float, float]
                (latitude, longitude) of the centre.
            radius: float
                Radius in m.
            fill_color: str
                Fill colour of the polygon.
            outline_color: str
                Outline colour of the polygon.
        """
        lat, lon = coords

        aeqd_proj = CRS.from_proj4(
            f"+proj=aeqd +lat_0={lat} +lon_0={lon} +x_0=0 +y_0=0"
        )
        tfmr = Transformer.from_proj(aeqd_proj, aeqd_proj.geodetic_crs)
        buf = Point(0, 0).buffer(radius)
        coords_list = transform(tfmr.transform, buf).exterior.coords[:]

        circle = [coord[::-1] for coord in coords_list]
        self.map_widget.set_polygon(
            circle, fill_color=fill_color, outline_color=outline_color
        )

    def calc_impact_velocity(
        self,
        projectile_diameter: float,
        projectile_density: float,
        velocity: float,
        impact_angle: float,
    ) -> tuple[float, float | None]:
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
        L_0 = projectile_diameter
        rho_i = projectile_density
        v_0 = velocity * 1000
        theta = impact_angle * (np.pi / 180)

        H = 8000
        C_D = 2
        g = App.EARTH_GRAVITY

        rho_0 = 1
        rho = lambda z: rho_0 * np.exp(-z / H)

        v = lambda z: v_0 * np.exp(-(3 * rho(z) * C_D * H) / (4 * rho_i * L_0 * float(np.sin(theta))))
        v_terminal = lambda L: np.sqrt(4 * rho_i * L * g / (3 * C_D * rho_0))

        v_surface = v(0)
        v_i = max(v_surface, v_terminal(L_0))
        burst_altitude = None

        Y = 10 ** (2.107 + 0.0624 * np.sqrt(rho_i))
        I_f = 4.07 * (C_D * H * Y) / (rho_i * L_0 * v_surface**2 * float(np.sin(theta)))

        if I_f < 1:
            z_star = -H * (np.log(Y / (rho_0 * v_surface**2)) + 1.308 - 0.314 * I_f - 1.303 * np.sqrt(1 - I_f))

            if z_star > 0:
                l = L_0 * float(np.sin(theta)) * np.sqrt(rho_i / (C_D * rho(z_star)))
                f_p = 7

                z_burst = z_star - 2 * H * np.log(1 + (l / (2 * H)) * np.sqrt(f_p**2 - 1))

                u = (z_star - max(z_burst, 0)) / H
                k = (2 * H / l) ** 2
                integral = H * L_0**2 * ((1 + k) * (np.exp(u) - 1) + k / 2 * (np.exp(2 * u) - 1) - 4 * k / 3 * (np.exp(1.5 * u) - 1))

                v_z_star = v(z_star)
                v_end = v_z_star * np.exp(-3 / 4 * (C_D * rho(z_star)) / (rho_i * L_0**3 * float(np.sin(theta))) * integral)

                if z_burst > 0:
                    burst_altitude = z_burst
                    v_i = max(v_end, v_terminal(L_0 / 2))
                else:
                    v_i = max(v_end, v_terminal(L_0))

        return v_i, burst_altitude

    def calc_thermal_radiation(
        self,
        projectile_diameter: float,
        projectile_density: float,
        impact_velocity: float,
    ) -> list[float]:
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
        L_0 = projectile_diameter
        rho_i = projectile_density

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
        self,
        projectile_diameter: float,
        projectile_density: float,
        impact_velocity: float,
        impact_angle: float,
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
        rho_t = App.TARGET_DENSITY
        g = App.EARTH_GRAVITY
        theta = np.radians(impact_angle)
        D_c = 3200

        D_tc = (
            1.161
            * (projectile_density / rho_t) ** (1 / 3)
            * projectile_diameter**0.78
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

    def mark_entry(self, entry: customtkinter.CTkEntry, valid: bool) -> None:
        """Colour the border of an input field to show whether it is valid.

        Args:
        -----
            entry: customtkinter.CTkEntry
                The input field.
            valid: bool
                True for the default border, False for the error colour.
        """
        entry.configure(
            border_color=self.default_border_color if valid else App.ERROR_COLOR
        )

    def read_value(
        self,
        key: str,
        entry: customtkinter.CTkEntry,
        store: list[float],
        required: bool = False,
    ) -> str | None:
        """Validate one input field against App.INPUT_RULES.

        Args:
        -----
            key: str
                Key of the rule in App.INPUT_RULES.
            entry: customtkinter.CTkEntry
                The input field to read.
            store: list[float]
                List that will hold the validated value.
            required: bool = False
                Whether an empty field counts as an error.

        Returns:
        --------
            An error message, or None if the field is valid 
            (or empty and not required).
        """
        label, unit, low, high, low_inclusive = App.INPUT_RULES[key]
        text = entry.get().strip()
        store.clear()

        if not text:
            self.mark_entry(entry, not required)
            return f"{label}: no value entered." if required else None

        try:
            value = float(text.replace(",", "."))
        except ValueError:
            self.mark_entry(entry, False)
            return f"{label}: \"{text}\" is not a number."

        too_low = value <= low if not low_inclusive else value < low
        if not np.isfinite(value) or too_low or value > high:
            self.mark_entry(entry, False)
            if low_inclusive:
                allowed = f"from {low:g} to {high:,.0f} {unit}"
            else:
                allowed = f"above {low:g} up to {high:,.0f} {unit}"
            return f"{label}: allowed range is {allowed}."

        store.append(value)
        self.mark_entry(entry, True)
        return None

    def validate_inputs(self) -> list[str]:
        """Validate all four input fields as required.

        Returns:
        --------
            Error messages for every empty or invalid field; 
            an empty list if all inputs are valid.
        """
        checks = (
            self.diameter_event,
            self.density_event,
            self.velocity_event,
            self.angle_event,
        )
        results = [check(required=True) for check in checks]
        return [error for error in results if error]

    def diameter_event(
        self, event: Event | None = None, required: bool = False
    ) -> str | None:
        """Validate the impactor diameter field (bound to key release).

        Args:
        -----
            event: Event | None = None
                Tk event, unused.
            required: bool = False
                Whether an empty field counts as an error.

        Returns:
        --------
            An error message, or None if the field is valid.
        """
        return self.read_value(
            "diameter", self.entry_diameter, self.projectile_diameter, required
        )

    def density_event(
        self, event: Event | None = None, required: bool = False
    ) -> str | None:
        """Validate the impactor density field (bound to key release).

        Args:
        -----
            event: Event | None = None
                Tk event, unused.
            required: bool = False
                Whether an empty field counts as an error.

        Returns:
        --------
            An error message, or None if the field is valid.
        """
        return self.read_value(
            "density", self.entry_density, self.projectile_density, required
        )

    def velocity_event(
        self, event: Event | None = None, required: bool = False
    ) -> str | None:
        """Validate the entry velocity field (bound to key release).

        Args:
        -----
            event: Event | None = None
                Tk event, unused.
            required: bool = False
                Whether an empty field counts as an error.

        Returns:
        --------
            An error message, or None if the field is valid.
        """
        return self.read_value(
            "velocity", self.entry_velocity, self.velocity, required
        )

    def angle_event(
        self, event: Event | None = None, required: bool = False
    ) -> str | None:
        """Validate the impact angle field (bound to key release).

        Args:
            event: Event | None = None
                Tk event, unused.
            required: bool = False
                Whether an empty field counts as an error.

        Returns:
            An error message, or None if the field is valid.
        """
        return self.read_value("angle", self.entry_angle, self.impact_angle, required)


if __name__ == "__main__":
    app = App()
    app.start()
