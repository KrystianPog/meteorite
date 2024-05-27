import customtkinter
from tkintermapview import TkinterMapView, decimal_to_osm, osm_to_decimal
from tkintermapview.canvas_polygon import CanvasPolygon
import numpy as np
import scipy.optimize as op
from typing import Tuple, List
from dataclasses import dataclass


PLACEHOLDER_NUMERICAL_VALUE = 1


customtkinter.set_default_color_theme("blue")


def add_circle(map_view: TkinterMapView, coords, radius, color):
    theta = np.linspace(0, 2 * np.pi, 100)

    x = radius * np.cos(theta)
    y = radius * np.sin(theta)

    new_coords = decimal_to_osm(*coords, 1)

    circle = [
        osm_to_decimal(x[i] + new_coords[0], y[i] + new_coords[1], 1)
        for i in range(100)
    ]

    return map_view.set_polygon(circle, fill_color=color, outline_color=color)


@dataclass
class DrawnThreeBalls:
    first_circle: CanvasPolygon
    second_circle: CanvasPolygon
    third_circle: CanvasPolygon

    def delete(self):
        self.first_circle.delete()
        self.second_circle.delete()
        self.third_circle.delete()


@dataclass
class ThreeBalls:
    coords: Tuple[float, float]
    outer_radius: float
    middle_radius: float
    inner_radius: float

    def draw(self, map_view: TkinterMapView):
        outer_ball = add_circle(map_view, self.coords, self.outer_radius, "yellow")
        middle_ball = add_circle(map_view, self.coords, self.middle_radius, "orange")
        inner_ball = add_circle(map_view, self.coords, self.inner_radius, "red")

        return DrawnThreeBalls(outer_ball, middle_ball, inner_ball)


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

        # if True draws only heat balls, if False draws only craters
        self.draw_heat_balls = True

        # ============ stored and drawn circles ============

        self.heat_balls: List[ThreeBalls] = []
        self.craters: List[ThreeBalls] = []
        self.drawn_heat_balls: List[DrawnThreeBalls] = []
        self.drawn_craters: List[DrawnThreeBalls] = []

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
            master=self.frame_left, placeholder_text="km/s"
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
            values=["Skutki termalne", "Wielkość krateru"],
            command=self.change_show_mode,
        )
        self.show_mode_optionemenu.grid(row=4, column=1, padx=(20, 20), pady=12)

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
        self.frame_right.grid_columnconfigure(0, weight=1)
        self.frame_right.grid_columnconfigure(1, weight=0)
        self.frame_right.grid_columnconfigure(2, weight=1)

        self.map_widget = TkinterMapView(self.frame_right, corner_radius=0)
        self.map_widget.grid(
            row=1,
            rowspan=1,
            column=0,
            columnspan=3,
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

        self.button_5 = customtkinter.CTkButton(
            master=self.frame_right, text="Szukaj", width=90, command=self.search_event
        )
        self.button_5.grid(row=0, column=1, sticky="w", padx=(12, 0), pady=12)

        # Set default values
        self.map_widget.set_address("Wrocław")
        self.map_option_menu.set("OpenStreetMap")
        self.appearance_mode_optionemenu.set("Jasny")
        self.show_mode_optionemenu.set("Skutki termalne")

    def drop_meteor(self, coords):
        if (
            self.projectile_density
            and self.projectile_diameter
            and self.impact_velocity
            and self.impact_angle
        ):
            projectile_diameter = self.projectile_density[0]
            projectile_density = self.projectile_diameter[0]
            impact_velocity = self.impact_velocity[0]
            impact_angle = self.impact_angle[0]

            r1, r2, r3 = self.calc_thermal_radiation(
                projectile_diameter, projectile_density, impact_velocity
            )

            heat_ball = ThreeBalls(coords, r1 * 1e-5, r2 * 1e-5, r3 * 1e-5)
            self.heat_balls.append(heat_ball)

            crater = ThreeBalls(coords, r1 * 1e-5, r2 * 1e-5, r3 * 1e-5)
            self.craters.append(crater)

            if self.draw_heat_balls:
                self.drawn_heat_balls.append(heat_ball.draw(self.map_widget))
            else:
                crater.draw(self.map_widget)

        print(self.drawn_craters, self.drawn_heat_balls)

    def start_drawing_heat_balls(self):
        if self.draw_heat_balls:
            return

        self.draw_heat_balls = True
        for crater in self.drawn_craters:
            crater.delete()
        self.drawn_craters = []

        for heat_ball in self.heat_balls:
            heat_ball.draw(self.map_widget)

    def start_drawing_craters(self):
        if not self.draw_heat_balls:
            return

        self.draw_heat_balls = False
        for heat_ball in self.drawn_heat_balls:
            heat_ball.delete()
        self.drawn_heat_balls = []

        for crater in self.craters:
            crater.draw(self.map_widget)

    def clear_drawings_and_memory(self):
        self.craters = []
        self.heat_balls = []
        for crater in self.drawn_craters:
            crater.delete()
        for heat_ball in self.drawn_heat_balls:
            heat_ball.delete()
        self.drawn_craters = []
        self.drawn_heat_balls = []

    def search_event(self, event=None):
        self.map_widget.set_address(self.entry_search.get())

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
        if new_show_mode == "Skutki termalne":
            self.draw_heat_balls = True
            print(self.draw_heat_balls)

        elif new_show_mode == "Wielkość krateru":
            self.draw_heat_balls = False
            print(self.draw_heat_balls)

    def on_closing(self, event=0):
        self.destroy()

    def start(self):
        self.mainloop()

    def calc_thermal_radiation(
        self,
        projectile_diameter,
        projectile_density,
        impact_velocity,
    ):
        if impact_velocity < 15:
            return None

        eta = 3 * 10 ** (-3)
        E = (
            np.pi
            / 12
            * projectile_density
            * projectile_diameter**3
            * (impact_velocity * 1000) ** 2
        )
        E_in_Mt = E * 2.39005736137667e-16

        R_f = 0.002 * E ** (1 / 3)
        R_E = 6378 * 10**3

        h = lambda r, val: (1 - np.cos(r / R_E)) * R_E - val
        delta = lambda r: np.arccos(h(r, 0) / R_f)

        f = lambda r: (2 / np.pi) * (delta(r) - (h(r, 0) / R_f) * np.sin(delta(r)))
        phi = lambda r: (eta * E) / (2 * np.pi * r**2)
        f_times_phi = lambda r, val: f(r) * phi(r) - val

        r_max = op.brentq(h, 0.001, np.pi * R_E, args=R_f)
        r1 = op.brentq(f_times_phi, 0.001, r_max, args=0.13 * 10**6 * E_in_Mt)
        r2 = op.brentq(f_times_phi, 0.001, r_max, args=0.25 * 10**6 * E_in_Mt)
        r3 = op.brentq(f_times_phi, 0.001, r_max, args=0.42 * 10**6 * E_in_Mt)

        return r1, r2, r3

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

    def density_event(self, event=None):
        density = self.entry_density.get()

        if self.projectile_density:
            self.projectile_density.pop()

        if density:
            self.projectile_density.append(float(density))

    def diameter_event(self, event=None):
        diameter = self.entry_diameter.get()

        if self.projectile_diameter:
            self.projectile_diameter.pop()

        if diameter:
            self.projectile_diameter.append(float(diameter))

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


if __name__ == "__main__":
    app = App()
    app.start()
