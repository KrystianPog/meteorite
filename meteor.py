import numpy as np
import customtkinter
from tkinter import messagebox
from tkintermapview import TkinterMapView

from pyproj import CRS, Transformer
from shapely.geometry import Point
from shapely.ops import transform


customtkinter.set_default_color_theme("blue")


class App(customtkinter.CTk):
    APP_NAME = "Meteor"
    WIDTH = 800
    HEIGHT = 500
    COLORS_THERMAL = ["yellow", "orange", "red"]
    COLORS_CRATER = ["#FFC26F", "#C38154", "#884A39"]

    TARGET_DENSITY = 2500
    EARTH_GRAVITY = 9.81
    ERROR_COLOR = "#D32F2F"

    INPUT_RULES = {
        "diameter": ("Średnica obiektu", "m", 0, 1e6, False),
        "density": ("Gęstość obiektu", "kg/m^3", 100, 2e4, True),
        "velocity": ("Prędkość wejścia", "km/s", 11, 72, True),
        "angle": ("Kąt uderzenia", "stopni", 0, 90, False),
    }

    def __init__(self, *args, **kwargs):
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

        self.frame_left.grid_rowconfigure(5, weight=1)
        self.frame_left.grid_rowconfigure(9, weight=1)

        self.appearance_mode_label = customtkinter.CTkLabel(
            self.frame_left, text="Średnica obiektu:", anchor="w"
        )
        self.appearance_mode_label.grid(row=0, column=0, padx=(20, 0), pady=(62, 5))
        self.entry_diameter = customtkinter.CTkEntry(
            master=self.frame_left, placeholder_text="m"
        )
        self.entry_diameter.grid(
            row=0, column=1, sticky="w", padx=(20, 20), pady=(62, 5)
        )
        self.entry_diameter.bind("<Leave>", self.diameter_event)

        self.appearance_mode_label = customtkinter.CTkLabel(
            self.frame_left, text="Gęstość obiektu:", anchor="w"
        )
        self.appearance_mode_label.grid(row=1, column=0, padx=(20, 0), pady=5)
        self.entry_density = customtkinter.CTkEntry(
            master=self.frame_left, placeholder_text="kg/m^3"
        )
        self.entry_density.grid(row=1, column=1, sticky="w", padx=(20, 20), pady=5)
        self.entry_density.bind("<Leave>", self.density_event)

        self.appearance_mode_label = customtkinter.CTkLabel(
            self.frame_left, text="Prędkość wejścia:", anchor="w"
        )
        self.appearance_mode_label.grid(row=2, column=0, padx=(20, 0), pady=5)
        self.entry_velocity = customtkinter.CTkEntry(
            master=self.frame_left, placeholder_text="km/s (>11 km/s)"
        )
        self.entry_velocity.grid(row=2, column=1, sticky="w", padx=(20, 20), pady=5)
        self.entry_velocity.bind("<Leave>", self.velocity_event)

        self.appearance_mode_label = customtkinter.CTkLabel(
            self.frame_left, text="Kąt uderzenia:", anchor="w"
        )
        self.appearance_mode_label.grid(row=3, column=0, padx=(20, 0), pady=5)
        self.entry_angle = customtkinter.CTkEntry(
            master=self.frame_left, placeholder_text="(w stopniach)"
        )
        self.entry_angle.grid(row=3, column=1, sticky="w", padx=(20, 20), pady=5)
        self.entry_angle.bind("<Leave>", self.angle_event)

        self.show_mode_label = customtkinter.CTkLabel(
            self.frame_left, text="Pokaż:", anchor="w"
        )
        self.show_mode_label.grid(row=4, column=0, padx=(20, 0), pady=10)
        self.show_mode_optionemenu = customtkinter.CTkOptionMenu(
            self.frame_left,
            values=["Wielkość krateru", "Skutki termalne"],
            command=self.change_show_mode,
        )
        self.show_mode_optionemenu.grid(row=4, column=1, padx=(20, 20), pady=12)

        self.legend_color1 = customtkinter.CTkLabel(
            self.frame_left, text=f"∎", text_color=App.COLORS_CRATER[2], anchor="w"
        )
        self.legend_color1.grid(row=6, column=0, padx=(0, 20), pady=(0, 2))

        self.legend_color2 = customtkinter.CTkLabel(
            self.frame_left, text=f"∎", text_color=App.COLORS_CRATER[1], anchor="w"
        )
        self.legend_color2.grid(row=7, column=0, padx=(0, 20), pady=(0, 2))

        self.legend_color3 = customtkinter.CTkLabel(
            self.frame_left, text=f"∎", text_color=App.COLORS_CRATER[0], anchor="w"
        )
        self.legend_color3.grid(row=8, column=0, padx=(0, 20), pady=(0, 2))

        self.legend_text1 = customtkinter.CTkLabel(
            self.frame_left, text=f"Głębokość:",
        )
        self.legend_text1.grid(row=6, column=0, columnspan=2, padx=(0, 55), pady=1)

        self.legend_text2 = customtkinter.CTkLabel(
            self.frame_left, text=f"Głębokość:",
        )
        self.legend_text2.grid(row=7, column=0, columnspan=2, padx=(0, 55), pady=1)

        self.legend_text3 = customtkinter.CTkLabel(
            self.frame_left, text=f"Głębokość:",
        )
        self.legend_text3.grid(row=8, column=0, columnspan=2, padx=(0, 55), pady=1)

        self.legend_value1 = customtkinter.CTkLabel(
            self.frame_left, text="", anchor="e"
        )
        self.legend_value1.grid(row=6, column=1, padx=(20, 0), pady=1)

        self.legend_value2 = customtkinter.CTkLabel(
            self.frame_left, text="", anchor="e"
        )
        self.legend_value2.grid(row=7, column=1, padx=(20, 0), pady=1)

        self.legend_value3 = customtkinter.CTkLabel(
            self.frame_left, text="", anchor="e"
        )
        self.legend_value3.grid(row=8, column=1, padx=(20, 0), pady=1)

        self.map_label = customtkinter.CTkLabel(
            self.frame_left, text="Wygląd:", anchor="w"
        )
        self.map_label.grid(row=10, column=0, padx=(20, 0), pady=12)
        self.map_option_menu = customtkinter.CTkOptionMenu(
            self.frame_left,
            values=["OpenStreetMap", "Google normalny", "Google satelitarny"],
            command=self.change_map,
        )
        self.map_option_menu.grid(row=10, column=1, padx=(20, 20), pady=12)

        self.appearance_mode_label = customtkinter.CTkLabel(
            self.frame_left, text="Tryb:", anchor="w"
        )
        self.appearance_mode_label.grid(row=11, column=0, padx=(20, 0), pady=12)
        self.appearance_mode_optionemenu = customtkinter.CTkOptionMenu(
            self.frame_left,
            values=["Jasny", "Ciemny", "Systemowy"],
            command=self.change_appearance_mode,
        )
        self.appearance_mode_optionemenu.grid(row=11, column=1, padx=(20, 20), pady=12)

        # ============ frame_right ============

        self.frame_right.grid_columnconfigure(0, weight=3)
        self.frame_right.grid_columnconfigure(1, weight=0)
        self.frame_right.grid_columnconfigure(2, weight=1)
        self.frame_right.grid_columnconfigure(3, weight=0)
        self.frame_right.grid_rowconfigure(1, weight=1)
        self.frame_right.grid_rowconfigure(0, weight=0)

        self.map_widget = TkinterMapView(self.frame_right, corner_radius=0)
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
            label="Zrzuć meteor", command=self.drop_meteor, pass_coords=True
        )

        self.entry_search = customtkinter.CTkEntry(
            master=self.frame_right, placeholder_text="wpisz adres"
        )
        self.entry_search.grid(row=0, column=0, sticky="we", padx=(12, 0), pady=12)
        self.entry_search.bind("<Return>", self.search_event)

        self.search_button = customtkinter.CTkButton(
            master=self.frame_right, text="Szukaj", width=90, command=self.search_event
        )
        self.search_button.grid(row=0, column=1, sticky="w", padx=(12, 0), pady=12)

        self.clear_button = customtkinter.CTkButton(
            master=self.frame_right,
            text="Wyczyść mapę",
            width=90,
            command=self.clear_event,
        )
        self.clear_button.grid(row=0, column=3, sticky="w", padx=(12, 20), pady=12)

        # Set default values
        self.default_border_color = self.entry_diameter.cget("border_color")
        self.map_widget.set_position(51.1089776, 17.0326689)
        self.map_widget.set_zoom(10)
        self.map_option_menu.set("OpenStreetMap")
        self.appearance_mode_optionemenu.set("Jasny")
        self.show_mode_optionemenu.set("Wielkość krateru")

    def search_event(self, event=None):
        self.map_widget.set_address(self.entry_search.get())

    def clear_event(self, event=None):
        self.coords.clear()

        self.crater_radius.clear()
        self.thermal_radius.clear()
        self.crater_depth.clear()

        self.map_widget.delete_all_polygon()
        self.clear_legend_values()

    def change_appearance_mode(self, new_appearance_mode: str):
        translations = {"Jasny": "Light", "Ciemny": "Dark", "Systemowy": "System"}
        customtkinter.set_appearance_mode(translations[new_appearance_mode])

    def change_map(self, new_map: str):
        if new_map == "OpenStreetMap":
            self.map_widget.set_tile_server(
                "https://a.tile.openstreetmap.org/{z}/{x}/{y}.png"
            )
        elif new_map == "Google normalny":
            self.map_widget.set_tile_server(
                "https://mt0.google.com/vt/lyrs=m&hl=en&x={x}&y={y}&z={z}&s=Ga",
                max_zoom=22,
            )
        elif new_map == "Google satelitarny":
            self.map_widget.set_tile_server(
                "https://mt0.google.com/vt/lyrs=s&hl=en&x={x}&y={y}&z={z}&s=Ga",
                max_zoom=22,
            )

    def change_show_mode(self, new_show_mode: str):
        coords = self.coords
        self.map_widget.delete_all_polygon()
        self.change_legend(new_show_mode)

        if new_show_mode == "Wielkość krateru":
            for index, radius_list in enumerate(self.crater_radius):
                self.draw_circles(coords[index], radius_list, App.COLORS_CRATER)

        elif new_show_mode == "Skutki termalne":
            for index, radius_list in enumerate(self.thermal_radius):
                self.draw_circles(coords[index], radius_list, App.COLORS_THERMAL)

    def change_legend(self, new_show_mode):
        self.clear_legend_values()

        if new_show_mode == "Wielkość krateru":
            self.legend_color1.configure(text_color=App.COLORS_CRATER[2])
            self.legend_color2.configure(text_color=App.COLORS_CRATER[1])
            self.legend_color3.configure(text_color=App.COLORS_CRATER[0])

            self.legend_text1.configure(text="Głębokość:")
            self.legend_text2.configure(text="Głębokość:")
            self.legend_text3.configure(text="Głębokość:")
            
            if self.crater_depth:
                max_depth, depth_inner, depth_middle = self.crater_depth[-1]
                self.legend_value1.configure(text=f"od {max_depth} m do {depth_inner} m")
                self.legend_value2.configure(text=f"od {depth_inner} m do {depth_middle} m")
                self.legend_value3.configure(text=f"od {depth_middle} m do 0 m")

        elif new_show_mode == "Skutki termalne":
            self.legend_color1.configure(text_color=App.COLORS_THERMAL[2])
            self.legend_color2.configure(text_color=App.COLORS_THERMAL[1])
            self.legend_color3.configure(text_color=App.COLORS_THERMAL[0])

            self.legend_text1.configure(text=f"Oparzenia 3. stopnia:")
            self.legend_text2.configure(text=f"Oparzenia 2. stopnia:")
            self.legend_text3.configure(text=f"Oparzenia 1. stopnia:")

            if self.thermal_radius:
                if self.thermal_radius[-1]:
                    r1, r2, r3 = self.thermal_radius[-1]
                    first_dg_radius = round(r1 / 1000, 2)
                    second_dg_radius = round(r2 / 1000, 2)
                    third_dg_radius = round(r3 / 1000, 2)

                    self.legend_value1.configure(text=f"{third_dg_radius} km")
                    self.legend_value2.configure(text=f"{second_dg_radius} km")
                    self.legend_value3.configure(text=f"{first_dg_radius} km")
                else:
                    self.legend_value1.configure(text="brak (v < 15 km/s)")

    def clear_legend_values(self):
        self.legend_value1.configure(text=f"")
        self.legend_value2.configure(text=f"")
        self.legend_value3.configure(text=f"")

    def on_closing(self, event=0):
        self.destroy()

    def start(self):
        self.mainloop()

    def drop_meteor(self, coords):
        errors = self.validate_inputs()
        if errors:
            messagebox.showwarning("Niepoprawne dane", "\n".join(errors))
            return

        show_mode = self.show_mode_optionemenu.get()

        projectile_diameter = self.projectile_diameter[0]
        projectile_density = self.projectile_density[0]
        velocity = self.velocity[0]
        impact_angle = self.impact_angle[0]

        with np.errstate(all="ignore"):
            impact_velocity = self.calc_impact_velocity(
                projectile_diameter, projectile_density, velocity, impact_angle
            )

            crater_list, crater_depths = self.calc_crater_dimensions(
                projectile_diameter, projectile_density, impact_velocity, impact_angle
            )

            thermal_list = self.calc_thermal_radiation(
                projectile_diameter, projectile_density, impact_velocity
            )

        results = [impact_velocity, *crater_list, *crater_depths, *thermal_list]
        if not np.all(np.isfinite(results)) or crater_list[0] <= 0:
            messagebox.showerror(
                "Błąd obliczeń",
                "Nie udało się obliczyć skutków dla podanych parametrów "
                "(obiekt prawdopodobnie wyhamowuje w atmosferze).",
            )
            return

        self.coords.append(coords)
        self.crater_radius.append(crater_list)
        self.crater_depth.append(crater_depths)
        self.thermal_radius.append(thermal_list)

        self.change_legend(show_mode)

        if show_mode == "Wielkość krateru":
            self.draw_circles(coords, crater_list, App.COLORS_CRATER)
        elif show_mode == "Skutki termalne":
            self.draw_circles(coords, thermal_list, App.COLORS_THERMAL)

    def draw_circles(self, coords, radii, colors):
        for radius, color in zip(radii, colors):
            if radius > 0:
                self.add_circle(coords, radius, color, color)

    def add_circle(self, coords, radius, fill_color, outline_color):
        """radius in meters"""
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
        projectile_diameter, 
        projectile_density, 
        velocity, 
        impact_angle,
    ):
        L_0 = projectile_diameter
        rho_i = projectile_density
        v_0 = velocity * 1000
        theta = impact_angle * (np.pi / 180)

        H = 8000
        C_D = 2

        rho_0 = 1
        rho = lambda z: rho_0 * np.exp(-z / H)

        v = lambda z: v_0 * np.exp(-(3 * rho(z) * C_D * H) / (4 * rho_i * L_0 * float(np.sin(theta))))
        v_i = v(0)

        Y = 10 ** (2.107 + 0.0624 * np.sqrt(rho_i))
        I_f = 4.07 * (C_D * H * Y) / (rho_i * L_0 * v_i**2 * float(np.sin(theta)))

        if I_f < 1:
            z_star = -H * (np.log(Y / (rho_0 * v_i**2)) + 1.308 - 0.314 * I_f - 1.303 * np.sqrt(1 - I_f))
            l = L_0 * float(np.sin(theta)) * np.sqrt(rho_i / (C_D * rho(z_star)))

            integral_0 = (H ** 3 * L_0 ** 2) / (3 * l ** 2) * (3 * (4 + (l / H) ** 2) * np.exp(z_star / H) + 6 * np.exp(2 * z_star / H) - 16 * np.exp(3 * z_star / (2 * H)) - 3 * (l / H) ** 2 - 2)

            v_z_star = v(z_star)
            v_i = v_z_star * np.exp(-3 / 4 * (C_D * rho(z_star)) / (rho_i * L_0**3 * float(np.sin(theta))) * integral_0)

        return v_i

    def calc_thermal_radiation(
        self,
        projectile_diameter,
        projectile_density,
        impact_velocity,
    ):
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

        radii = []
        r = 0
        diff = 1

        for threshold in (third_dg_burn, second_dg_burn, first_dg_burn):
            while h(r) < R_f:
                r = r + diff

                if f_times_phi(r) < threshold:
                    break

            radii.append(max(r - diff, 0))

        return radii[::-1]

    def calc_crater_dimensions(
        self,
        projectile_diameter,
        projectile_density,
        impact_velocity,
        impact_angle,
    ):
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

    def mark_entry(self, entry, valid):
        entry.configure(
            border_color=self.default_border_color if valid else App.ERROR_COLOR
        )

    def read_value(self, key, entry, store, required=False):
        label, unit, low, high, low_inclusive = App.INPUT_RULES[key]
        text = entry.get().strip()
        store.clear()

        if not text:
            self.mark_entry(entry, not required)
            return f"{label}: brak wartości." if required else None

        try:
            value = float(text.replace(",", "."))
        except ValueError:
            self.mark_entry(entry, False)
            return f"{label}: \"{text}\" nie jest liczbą."

        too_low = value <= low if not low_inclusive else value < low
        if not np.isfinite(value) or too_low or value > high:
            self.mark_entry(entry, False)
            if low_inclusive:
                allowed = f"od {low:g} do {high:,.0f} {unit}"
            else:
                allowed = f"powyżej {low:g} do {high:,.0f} {unit}"
            return f"{label}: dozwolony zakres to {allowed}."

        store.append(value)
        self.mark_entry(entry, True)
        return None

    def validate_inputs(self):
        checks = (
            self.diameter_event,
            self.density_event,
            self.velocity_event,
            self.angle_event,
        )
        results = [check(required=True) for check in checks]
        return [error for error in results if error]

    def diameter_event(self, event=None, required=False):
        return self.read_value(
            "diameter", self.entry_diameter, self.projectile_diameter, required
        )

    def density_event(self, event=None, required=False):
        return self.read_value(
            "density", self.entry_density, self.projectile_density, required
        )

    def velocity_event(self, event=None, required=False):
        return self.read_value(
            "velocity", self.entry_velocity, self.velocity, required
        )

    def angle_event(self, event=None, required=False):
        return self.read_value("angle", self.entry_angle, self.impact_angle, required)


if __name__ == "__main__":
    app = App()
    app.start()
