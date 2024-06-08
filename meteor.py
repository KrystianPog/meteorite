import numpy as np
import scipy.integrate as integrate

import customtkinter
from tkintermapview import TkinterMapView

from pyproj import CRS, Transformer
from shapely.geometry import Point
from shapely.ops import transform

customtkinter.set_default_color_theme("blue")

PLACEHOLDER_NUMERICAL_VALUE = 1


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
        self.impact_velocity = []
        self.impact_angle = []

        self.coords = []
        self.thermal_radius = []
        self.crater_radius = []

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
            self.frame_left, text="Prędkość uderzenia:", anchor="w"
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

        self.legend = customtkinter.CTkLabel(
            self.frame_left, text=f"Opażenia 3. stopnia (czerwony)\n Opażenia 2. stopnia (pomarańczowy)\n Opażenia 1. stopnia (żółty)",
        )
        self.legend.grid(row=5, column=0, padx=(20,20),pady=10)
        self.map_label = customtkinter.CTkLabel(
            self.frame_left, text="Wygląd:", anchor="w"
        )
        self.map_label.grid(row=6, column=0, padx=(20, 0), pady=12)
        self.map_option_menu = customtkinter.CTkOptionMenu(
            self.frame_left,
            values=["OpenStreetMap", "Google normalny", "Google satelitarny"],
            command=self.change_map,
        )
        self.map_option_menu.grid(row=6, column=1, padx=(20, 20), pady=12)

        self.appearance_mode_label = customtkinter.CTkLabel(
            self.frame_left, text="Tryb:", anchor="w"
        )
        self.appearance_mode_label.grid(row=7, column=0, padx=(20, 0), pady=12)
        self.appearance_mode_optionemenu = customtkinter.CTkOptionMenu(
            self.frame_left,
            values=["Jasny", "Ciemny", "Systemowy"],
            command=self.change_appearance_mode,
        )
        self.appearance_mode_optionemenu.grid(row=7, column=1, padx=(20, 20), pady=12)

        # ============ frame_right ============

        self.frame_right.grid_rowconfigure(1, weight=1)
        self.frame_right.grid_rowconfigure(0, weight=0)
        self.frame_right.grid_columnconfigure(0, weight=3)
        self.frame_right.grid_columnconfigure(1, weight=0)
        self.frame_right.grid_columnconfigure(2, weight=1)
        self.frame_right.grid_columnconfigure(3, weight=0)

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
            master=self.frame_right, text="Wyczyść mapę", width=90, command=self.clear_event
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
        self.map_widget.delete_all_polygon()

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

        # Do zrobienia żeby rysował promienie krateru z listy
        if new_show_mode == "Wielkość krateru":
            self.map_widget.delete_all_polygon()

            for index, radius_list in enumerate(self.crater_radius):

                if radius_list != None:
                    pass
        #

        elif new_show_mode == "Skutki termalne":
            self.map_widget.delete_all_polygon()
            colors_list = ["yellow", "orange", "red"]

            for i, radius_list in enumerate(self.thermal_radius):

                for j, radius in enumerate(radius_list):
                    self.add_circle(coords[i], radius, colors_list[j], colors_list[j])

    def on_closing(self, event=0):
        self.destroy()

    def start(self):
        self.mainloop()

    def drop_meteor(self, coords):
        show_mode = self.show_mode_optionemenu.get()

        if self.projectile_density and self.projectile_diameter and self.impact_velocity and self.impact_angle:
            projectile_diameter = self.projectile_diameter[0]
            projectile_density = self.projectile_density[0]
            impact_velocity = self.impact_velocity[0]
            impact_angle = self.impact_angle[0]

            self.coords.append(coords)

            # Do zrobienia żeby zapisywały promienie krateru i rysowało koła jak niżej w Skutkach termalnych
            a = self.calc_crater_dimensions(projectile_diameter, projectile_density, impact_velocity, impact_angle)
            self.crater_radius.append(a)

            r_list = self.calc_thermal_radiation(projectile_diameter, projectile_density, impact_velocity, impact_angle)
            self.thermal_radius.append(r_list)

            if show_mode == "Wielkość krateru":
                pass
            #

            elif show_mode == "Skutki termalne":
                colors_list = ["yellow", "orange", "red"]

                for index, radius in enumerate(r_list):
                    self.add_circle(coords, radius, colors_list[index], colors_list[index])
        print(self.thermal_radius)
        
        self.legend.configure(text=f"Opażenia 3. stopnia (czerwony):{self.thermal_radius[-1][2]/1000 if len(self.thermal_radius)>0 else False} km\n Opażenia 2. stopnia (pomarańczowy): {self.thermal_radius[-1][1]/1000 if len(self.thermal_radius)>0 else False} km\n Opażenia 1. stopnia (żółty): {self.thermal_radius[-1][0]/1000 if len(self.thermal_radius)>0 else False} km")
    def add_circle(self, coords, radius, fill_color, outline_color):
        """radius in meters"""
        lat, lon = coords

        aeqd_proj = CRS.from_proj4(
            f"+proj=aeqd +lat_0={lat} +lon_0={lon} +x_0=0 +y_0=0")
        tfmr = Transformer.from_proj(aeqd_proj, aeqd_proj.geodetic_crs)
        buf = Point(0, 0).buffer(radius)
        coords_list = transform(tfmr.transform, buf).exterior.coords[:]

        circle = [coord[::-1] for coord in coords_list]
        self.map_widget.set_polygon(circle, fill_color=fill_color, outline_color=outline_color)

    def calc_thermal_radiation(
        self,
        projectile_diameter,
        projectile_density,
        impact_velocity,
        impact_angle,
    ):
        r_list = []
        L_0 = projectile_diameter
        rho_i = projectile_density
        v_0 = impact_velocity * 1000
        theta = impact_angle * (np.pi / 180)

        H = 8000
        C_D = 2

        rho_0 = 1
        rho = lambda z: rho_0 * np.exp(-z / H)

        v = lambda z: v_0 * np.exp(- (3 * rho(z) * C_D * H) / (4 * rho_i * L_0 * np.sin(theta)))
        v_i = v(0)

        Y = 10 ** (2.107 + 0.0624 * np.sqrt(rho_i))
        I_f = 4.07 * (C_D * H * Y) / (rho_i * L_0 * v_i**2 * np.sin(theta))

        if I_f < 1:
            z_star = - H * (np.log(Y / (rho_0 * v_i**2)) + 1.308 - 0.314 * I_f - 1.303 * np.sqrt(1 - I_f))
            l = L_0 * np.sin(theta) * np.sqrt(rho_i / (C_D * rho(z_star)))

            L = lambda z: L_0 * np.sqrt(1 + (2 * H / l)**2 * (np.exp((z_star - z) / (2 * H)) - 1) ** 2)

            func = lambda z: np.exp((z_star - z) / H) * L(z)**2
            integral = lambda z: integrate.quad(func, z, z_star)[0]

            v_z_star = v(z_star)
            v = lambda z: v_z_star * np.exp(-3 / 4 * (C_D * rho(z_star)) / (rho_i * L_0 ** 3 * np.sin(theta)) * integral(z))

        if v(0) < 15000:
            return r_list

        eta = 3 * 10 ** (-3)
        E = np.pi / 12 * rho_i * L_0 ** 3 * v_i ** 2
        E_in_Mt = E * 2.39005736137667E-16

        R_f = 0.002 * E ** (1/3)
        R_E = 6378 * 10**3

        h = lambda r: (1 - np.cos(r / R_E)) * R_E
        delta = lambda r: np.arccos(h(r) / R_f)

        f = lambda r: (2 / np.pi) * (delta(r) - ((h(r) / R_f) * np.sin(delta(r))))
        phi = lambda r: (eta * E) / (2 * np.pi * r ** 2)
        f_times_phi = lambda r: f(r) * phi(r)

        first_dg_burn = 0.13 * 10**6 * (E_in_Mt**(1/6))
        second_dg_burn = 0.25 * 10**6 * (E_in_Mt**(1/6))
        third_dg_burn = 0.42 * 10**6 * (E_in_Mt**(1/6))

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
        planet_density = PLACEHOLDER_NUMERICAL_VALUE
        planet_gravity = PLACEHOLDER_NUMERICAL_VALUE
        C = PLACEHOLDER_NUMERICAL_VALUE

        earth_level_diameter = (
            C
            * (np.sin(impact_angle) * projectile_density / planet_density) ** (1 / 3)
            * (projectile_diameter**7 * impact_velocity**4 * planet_gravity ** (-2))
            ** (1 / 9)
        )

        depth = earth_level_diameter / (2 * np.sqrt(2))

        return (earth_level_diameter, depth)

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

        if self.impact_velocity:
            self.impact_velocity.pop()

        if velocity:
            self.impact_velocity.append(float(velocity))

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
