import numpy as np
import scipy.integrate as integrate

import customtkinter
from tkintermapview import TkinterMapView

from pyproj import CRS, Transformer
from shapely.geometry import Point
from shapely.ops import transform

customtkinter.set_default_color_theme("blue")

COLORS_THERMAL = ["yellow", "orange", "red"]
COLORS_CRATER = ["#FFC26F", "#C38154", "#884A39"]


class App(customtkinter.CTk):
    APP_NAME = "Meteor"
    WIDTH = 800
    HEIGHT = 500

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

        self.legend_1a = customtkinter.CTkLabel(
            self.frame_left, text=f"Głębokość:",
        )
        self.legend_1a.grid(row=6, column=0, columnspan=2, padx=(0, 55), pady=1)

        self.legend_1b = customtkinter.CTkLabel(
            self.frame_left, text=f"Głębokość:",
        )
        self.legend_1b.grid(row=7, column=0, columnspan=2, padx=(0, 55), pady=1)

        self.legend_1c = customtkinter.CTkLabel(
            self.frame_left, text=f"Głębokość:",
        )
        self.legend_1c.grid(row=8, column=0, columnspan=2, padx=(0, 55), pady=1)

        self.legend_2a = customtkinter.CTkLabel(
            self.frame_left, text="", anchor="e"
        )
        self.legend_2a.grid(row=6, column=1, padx=(20, 0), pady=1)

        self.legend_2b = customtkinter.CTkLabel(
            self.frame_left, text="", anchor="e"
        )
        self.legend_2b.grid(row=7, column=1, padx=(20, 0), pady=1)

        self.legend_2c = customtkinter.CTkLabel(
            self.frame_left, text="", anchor="e"
        )
        self.legend_2c.grid(row=8, column=1, padx=(20, 0), pady=1)

        self.legend_3a = customtkinter.CTkLabel(
            self.frame_left, text=f"∎", text_color="#884A39", anchor="w"
        )
        self.legend_3a.grid(row=6, column=0, padx=(0, 15), pady=1)

        self.legend_3b = customtkinter.CTkLabel(
            self.frame_left, text=f"∎", text_color="#C38154", anchor="w"
        )
        self.legend_3b.grid(row=7, column=0, padx=(0, 15), pady=1)

        self.legend_3c = customtkinter.CTkLabel(
            self.frame_left, text=f"∎", text_color="#FFC26F", anchor="w"
        )
        self.legend_3c.grid(row=8, column=0, padx=(0, 15), pady=1)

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

        self.legend_2a.configure(text=f"")
        self.legend_2b.configure(text=f"")
        self.legend_2c.configure(text=f"")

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

        if new_show_mode == "Wielkość krateru":
            self.map_widget.delete_all_polygon()

            self.legend_1a.configure(text="Głębokość:")
            self.legend_1b.configure(text="Głębokość:")
            self.legend_1c.configure(text="Głębokość:")
            
            self.legend_3a.configure(text_color="#884A39")
            self.legend_3b.configure(text_color="#C38154")
            self.legend_3c.configure(text_color="#FFC26F")
            
            if self.crater_depth:
                max_depth, two_thirds, one_third  = self.crater_depth[-1]
                self.legend_2a.configure(text=f"od {max_depth} m do {two_thirds} m")
                self.legend_2b.configure(text=f"od {two_thirds} m do {one_third} m")
                self.legend_2c.configure(text=f"od {one_third} m do 0 m")

            for index, radius_list in enumerate(self.crater_radius):
                for radius, color in zip(radius_list, COLORS_CRATER):
                    self.add_circle(coords[index], radius, color, color)

        elif new_show_mode == "Skutki termalne":
            self.map_widget.delete_all_polygon()
            self.legend_1a.configure(text=f"Oparzenia 3. stopnia:")
            self.legend_1b.configure(text=f"Oparzenia 2. stopnia:")
            self.legend_1c.configure(text=f"Oparzenia 1. stopnia:")

            self.legend_3a.configure(text_color="red")
            self.legend_3b.configure(text_color="orange")
            self.legend_3c.configure(text_color="yellow")

            if self.thermal_radius:
                r1, r2, r3 = self.thermal_radius[-1]
                first_dg_radius = round(r1 / 1000, 2)
                second_dg_radius = round(r2 / 1000, 2)
                third_dg_radius = round(r3 / 1000, 2)

                self.legend_2a.configure(text=f"{third_dg_radius} km")
                self.legend_2b.configure(text=f"{second_dg_radius} km")
                self.legend_2c.configure(text=f"{first_dg_radius} km")

            else:
                self.legend_2a.configure(text=f"")
                self.legend_2b.configure(text=f"")
                self.legend_2c.configure(text=f"")

            for index, radius_list in enumerate(self.thermal_radius):
                for radius, color in zip(radius_list, COLORS_THERMAL):
                    self.add_circle(coords[index], radius, color, color)

    def on_closing(self, event=0):
        self.destroy()

    def start(self):
        self.mainloop()

    def drop_meteor(self, coords):
        show_mode = self.show_mode_optionemenu.get()

        if (
            self.projectile_density
            and self.projectile_diameter
            and self.velocity
            and self.impact_angle
        ):
            projectile_diameter = self.projectile_diameter[0]
            projectile_density = self.projectile_density[0]
            velocity = self.velocity[0]
            impact_angle = self.impact_angle[0]

            self.coords.append(coords)

            impact_velocity = self.calc_impact_velocity(
                projectile_diameter, projectile_density, velocity, impact_angle
            )

            crater_list, crater_depths = self.calc_crater_dimensions(
                projectile_diameter, projectile_density, impact_velocity, impact_angle
            ) 
            
            self.crater_radius.append(crater_list)
            self.crater_depth.append(crater_depths)

            thermal_list = self.calc_thermal_radiation(
                projectile_diameter, projectile_density, impact_velocity
            )
            self.thermal_radius.append(thermal_list)

            if show_mode == "Wielkość krateru":
                self.legend_1a.configure(text="Głębokość:")
                self.legend_1b.configure(text="Głębokość:")
                self.legend_1c.configure(text="Głębokość:")
                
                max_depth, two_thirds, one_third  = crater_depths
                self.legend_2a.configure(text=f"od {max_depth} m do {two_thirds} m")
                self.legend_2b.configure(text=f"od {two_thirds} m do {one_third} m")
                self.legend_2c.configure(text=f"od {one_third} m do 0 m")

                self.legend_3a.configure(text_color="#884A39")
                self.legend_3b.configure(text_color="#C38154")
                self.legend_3c.configure(text_color="#FFC26F")

                for radius, color in zip(crater_list, COLORS_CRATER):
                    self.add_circle(coords, radius, color, color)

            elif show_mode == "Skutki termalne":
                self.map_widget.delete_all_polygon()
                self.legend_1a.configure(text=f"Oparzenia 3. stopnia:")
                self.legend_1b.configure(text=f"Oparzenia 2. stopnia:")
                self.legend_1c.configure(text=f"Oparzenia 1. stopnia:")

                self.legend_3a.configure(text_color="red")
                self.legend_3b.configure(text_color="orange")
                self.legend_3c.configure(text_color="yellow")

                if thermal_list:
                    r1, r2, r3 = thermal_list
                    first_dg_radius = round(r1 / 1000)
                    second_dg_radius = round(r2 / 1000)
                    third_dg_radius = round(r3 / 1000)

                    self.legend_2a.configure(text=f"{third_dg_radius} km")
                    self.legend_2b.configure(text=f"{second_dg_radius} km")
                    self.legend_2c.configure(text=f"{first_dg_radius} km")

                else:
                    self.legend_2a.configure(text=f"")
                    self.legend_2b.configure(text=f"")
                    self.legend_2c.configure(text=f"")

                for radius, color in zip(thermal_list, COLORS_THERMAL):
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
        self, projectile_diameter, projectile_density, velocity, impact_angle
    ):
        L_0 = projectile_diameter
        rho_i = projectile_density
        v_0 = velocity * 1000
        theta = impact_angle * (np.pi / 180)

        H = 8000
        C_D = 2

        rho_0 = 1
        rho = lambda z: rho_0 * np.exp(-z / H)

        v = lambda z: v_0 * np.exp(
            -(3 * rho(z) * C_D * H) / (4 * rho_i * L_0 * float(np.sin(theta)))
        )
        v_i = v(0)

        Y = 10 ** (2.107 + 0.0624 * np.sqrt(rho_i))
        I_f = 4.07 * (C_D * H * Y) / (rho_i * L_0 * v_i**2 * float(np.sin(theta)))

        if I_f < 1:
            z_star = -H * (
                np.log(Y / (rho_0 * v_i**2))
                + 1.308
                - 0.314 * I_f
                - 1.303 * np.sqrt(1 - I_f)
            )
            l = L_0 * float(np.sin(theta)) * np.sqrt(rho_i / (C_D * rho(z_star)))

            L = lambda z: L_0 * np.sqrt(
                1 + (2 * H / l) ** 2 * (np.exp((z_star - z) / (2 * H)) - 1) ** 2
            )

            integral_0 = (H ** 3 * L_0 ** 2) / (3 * l ** 2) * (3 * (4 + (l / H) ** 2) * np.exp(z_star / H) + 6 * np.exp(2 * z_star / H) - 16 * np.exp(3 * z_star / (2 * H)) - 3 * (l / H) ** 2 - 2)

            v_z_star = v(z_star)
            v = lambda z: v_z_star * np.exp(
                -3
                / 4
                * (C_D * rho(z_star))
                / (rho_i * L_0**3 * float(np.sin(theta)))
                * integral_0
            )

        return v(0)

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

        r = 0
        diff = 1

        while h(r) < R_f:
            r = r + diff

            if f_times_phi(r) < third_dg_burn:
                r_list.append(r - diff)
                break

        while h(r) < R_f:
            r = r + diff

            if f_times_phi(r) < second_dg_burn:
                r_list.append(r - diff)
                break

        while h(r) < R_f:
            r = r + diff

            if f_times_phi(r) < first_dg_burn:
                r_list.append(r - diff)
                break

        return r_list[::-1]

    def calc_crater_dimensions(
        self,
        projectile_diameter,
        projectile_density,
        impact_velocity,
        impact_angle,
    ):
        planet_density = 5500
        planet_gravity = 9.81
        C = 1.161
        
        crater_radius = []
        crater_depths = []

        earth_level_diameter = (
            C
            * (float(np.sin(impact_angle)) * projectile_density / planet_density)
            ** (1 / 3)
            * (projectile_diameter**7 * impact_velocity**4 * planet_gravity ** (-2))
            ** (1 / 9)
        )
        
        depth = lambda c, M : M * (1 - c) * (c - 1)

        if earth_level_diameter <= 3200:
            multiplier = 1.25
            crater_diameter = multiplier * earth_level_diameter
            sqrt2 = np.sqrt(2)
            d_tc = earth_level_diameter / (2 * sqrt2)
            h_fr = (
                sqrt2
                * earth_level_diameter
                * (1 - multiplier)
                / 2
                * (-multiplier - 1)
                / 2
            )
            V_br = 0.032 * crater_diameter**3
            t_br = 2.8 * V_br * (d_tc + h_fr) / (d_tc * earth_level_diameter**2)
            
            max_depth = d_tc + h_fr - t_br
        else:
            crater_diameter = 1.17 * (earth_level_diameter ** (1.13) / 3200 ** (0.13))
            max_depth = 0.294 * crater_diameter ** (0.301)
        
        crater_radius.append((radius := crater_diameter / 2))
        crater_radius.append(radius * 0.66)
        crater_radius.append(radius * 0.33)
        
        two_thirds = depth(0.66, max_depth)
        one_third = depth(0.33, max_depth)
        
        crater_depths.append(round(max_depth, 2))
        crater_depths.append(-round(two_thirds, 2))
        crater_depths.append(-round(one_third, 2))

        return crater_radius, crater_depths

    ####################################################################
    # Dodaj checki do parametrów czy nie są np prędkość = gyewgfa

    def diameter_event(self, event=None):
        diameter = self.entry_diameter.get()

        if self.projectile_diameter:
            self.projectile_diameter.pop()

        if diameter:
            self.projectile_diameter.append(float(diameter))

    def density_event(self, event=None):
        density = self.entry_density.get()

        if self.projectile_density:
            self.projectile_density.pop()

        if density:
            self.projectile_density.append(float(density))

    def velocity_event(self, event=None):
        velocity = self.entry_velocity.get()

        if self.velocity:
            self.velocity.pop()

        if velocity:
            self.velocity.append(float(velocity))

    def angle_event(self, event=None):
        angle = self.entry_angle.get()

        if self.impact_angle:
            self.impact_angle.pop()

        if angle:
            self.impact_angle.append(float(angle))


####################################################################


if __name__ == "__main__":
    app = App()
    app.start()
