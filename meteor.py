import customtkinter
from tkintermapview import TkinterMapView, decimal_to_osm, osm_to_decimal
import numpy as np

customtkinter.set_default_color_theme("blue")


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
        self.bind("<Command-w>", self.on_closing)
        self.createcommand('tk::mac::Quit', self.on_closing)

        # ============ create two CTkFrames ============

        self.grid_columnconfigure(0, weight=0)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.frame_left = customtkinter.CTkFrame(master=self, width=150, corner_radius=0, fg_color=None)
        self.frame_left.grid(row=0, column=0, padx=0, pady=0, sticky="nsew")

        self.frame_right = customtkinter.CTkFrame(master=self, corner_radius=0)
        self.frame_right.grid(row=0, column=1, rowspan=1, pady=0, padx=0, sticky="nsew")

        # ============ frame_left ============

        self.frame_left.grid_rowconfigure(4, weight=1)

        self.appearance_mode_label = customtkinter.CTkLabel(self.frame_left, text="Średnica obiektu:", anchor="w")
        self.appearance_mode_label.grid(row=0, column=0, padx=(20, 0), pady=(62,5))
        self.entry = customtkinter.CTkEntry(master=self.frame_left,
                                            placeholder_text="m")
        self.entry.grid(row=0, column=1, sticky="w", padx=(20, 20), pady=(62,5))

        self.appearance_mode_label = customtkinter.CTkLabel(self.frame_left, text="Gęstość obiektu:", anchor="w")
        self.appearance_mode_label.grid(row=1, column=0, padx=(20, 0), pady=5)
        self.entry = customtkinter.CTkEntry(master=self.frame_left,
                                            placeholder_text="kg/m^3")
        self.entry.grid(row=1, column=1, sticky="w", padx=(20, 20), pady=5)

        self.appearance_mode_label = customtkinter.CTkLabel(self.frame_left, text="Prędkość uderzenia:", anchor="w")
        self.appearance_mode_label.grid(row=2, column=0, padx=(20, 0), pady=5)
        self.entry = customtkinter.CTkEntry(master=self.frame_left,
                                            placeholder_text="km/s")
        self.entry.grid(row=2, column=1, sticky="w", padx=(20, 20), pady=5)

        self.appearance_mode_label = customtkinter.CTkLabel(self.frame_left, text="Kąt uderzenia:", anchor="w")
        self.appearance_mode_label.grid(row=3, column=0, padx=(20, 0), pady=5)
        self.entry = customtkinter.CTkEntry(master=self.frame_left,
                                            placeholder_text="(w stopniach)")
        self.entry.grid(row=3, column=1, sticky="w", padx=(20, 20), pady=5)

        self.map_label = customtkinter.CTkLabel(self.frame_left, text="Wygląd:", anchor="w")
        self.map_label.grid(row=5, column=0, padx=(20, 0), pady=12)
        self.map_option_menu = customtkinter.CTkOptionMenu(self.frame_left, values=["OpenStreetMap", "Google normalny", "Google satelitarny"],
                                                                       command=self.change_map)
        self.map_option_menu.grid(row=5, column=1, padx=(20, 20), pady=12)

        self.appearance_mode_label = customtkinter.CTkLabel(self.frame_left, text="Tryb:", anchor="w")
        self.appearance_mode_label.grid(row=6, column=0, padx=(20, 0), pady=12)
        self.appearance_mode_optionemenu = customtkinter.CTkOptionMenu(self.frame_left, values=["Jasny", "Ciemny", "Systemowy"],
                                                                       command=self.change_appearance_mode)
        self.appearance_mode_optionemenu.grid(row=6, column=1, padx=(20, 20), pady=12)

        # ============ frame_right ============

        self.frame_right.grid_rowconfigure(1, weight=1)
        self.frame_right.grid_rowconfigure(0, weight=0)
        self.frame_right.grid_columnconfigure(0, weight=1)
        self.frame_right.grid_columnconfigure(1, weight=0)
        self.frame_right.grid_columnconfigure(2, weight=1)

        self.map_widget = TkinterMapView(self.frame_right, corner_radius=0)
        self.map_widget.grid(row=1, rowspan=1, column=0, columnspan=3, sticky="nswe", padx=(0, 0), pady=(0, 0))
        self.map_widget.add_right_click_menu_command(label="Upuść obiekt", command=self.add_circle, pass_coords=True)

        self.entry = customtkinter.CTkEntry(master=self.frame_right,
                                            placeholder_text="wpisz adres")
        self.entry.grid(row=0, column=0, sticky="we", padx=(12, 0), pady=12)
        self.entry.bind("<Return>", self.search_event)

        self.button_5 = customtkinter.CTkButton(master=self.frame_right,
                                                text="Szukaj",
                                                width=90,
                                                command=self.search_event)
        self.button_5.grid(row=0, column=1, sticky="w", padx=(12, 0), pady=12)

        # Set default values
        self.map_widget.set_address("Wrocław")
        self.map_option_menu.set("OpenStreetMap")
        self.appearance_mode_optionemenu.set("Jasny")

    def search_event(self, event=None):
        self.map_widget.set_address(self.entry.get())

    def change_appearance_mode(self, new_appearance_mode: str):
        translations = {"Jasny": "Light", "Ciemny": "Dark", "Systemowy": "System"}
        customtkinter.set_appearance_mode(translations[new_appearance_mode])

    def change_map(self, new_map: str):
        if new_map == "OpenStreetMap":
            self.map_widget.set_tile_server("https://a.tile.openstreetmap.org/{z}/{x}/{y}.png")
        elif new_map == "Google normalny":
            self.map_widget.set_tile_server("https://mt0.google.com/vt/lyrs=m&hl=en&x={x}&y={y}&z={z}&s=Ga", max_zoom=22)
        elif new_map == "Google satelitarny":
            self.map_widget.set_tile_server("https://mt0.google.com/vt/lyrs=s&hl=en&x={x}&y={y}&z={z}&s=Ga", max_zoom=22)

    def on_closing(self, event=0):
        self.destroy()

    def start(self):
        self.mainloop()

    def add_circle(self, coords):
        theta = np.linspace(0, 2*np.pi, 100)
        r = np.sqrt(0.00000006)

        x = r*np.cos(theta)
        y = r*np.sin(theta)

        new_coords = decimal_to_osm(*coords, 1)

        circle = [osm_to_decimal(x[i] + new_coords[0], y[i] + new_coords[1], 1) for i in range(100)]

        self.map_widget.set_polygon(circle)


if __name__ == "__main__":
    app = App()
    app.start()