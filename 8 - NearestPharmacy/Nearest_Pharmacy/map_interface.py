"""Tkinter user interface for the nearest pharmacy finder."""

import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

from tkintermapview import TkinterMapView

from pharmacy_data import (
    Pharmacy,
    find_nearest_pharmacy,
    is_inside_country,
    load_country_boundary,
    load_pharmacies,
)


class PharmacyFinderApp:
    """Build and manage the nearest-pharmacy desktop application."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Nearest Pharmacy Finder")
        self.root.geometry("1100x700")

        data_directory = Path(__file__).parent / "data"

        try:
            self.pharmacies = load_pharmacies(
                data_directory / "Iran_phar.kml"
            )
            self.iran_boundary = load_country_boundary(
                data_directory / "Iran_boundary.geojson"
            )
        except (OSError, ValueError, KeyError, TypeError) as exc:
            messagebox.showerror(
                "Startup Error",
                f"The application could not load its data files.\n\n{exc}",
                parent=self.root,
            )
            self.root.destroy()
            return

        self.user_marker = None
        self.pharmacy_marker = None

        self.create_widgets()

    def create_widgets(self) -> None:
        """Create the main layout, map, and control panel."""
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill="both", expand=True, padx=10, pady=10)

        self.create_map(main_frame)
        self.create_control_panel(main_frame)

    def create_map(self, parent: ttk.Frame) -> None:
        """Create and configure the interactive map."""
        self.map_widget = TkinterMapView(parent, corner_radius=5)
        self.map_widget.pack(side="left", fill="both", expand=True)
        self.map_widget.set_position(32.4279, 53.6880)
        self.map_widget.set_zoom(5)
        self.map_widget.add_left_click_map_command(self.on_map_click)

    def create_control_panel(self, parent: ttk.Frame) -> None:
        """Create coordinate inputs, search button, and result labels."""
        control_frame = ttk.Frame(parent, width=280)
        control_frame.pack(side="right", fill="y", padx=10)

        ttk.Label(
            control_frame,
            text="Nearest Pharmacy Finder",
            font=("Arial", 14, "bold"),
        ).pack(pady=15)

        ttk.Label(control_frame, text="Latitude:").pack(anchor="w")
        self.latitude_entry = ttk.Entry(control_frame)
        self.latitude_entry.pack(fill="x", pady=5)

        ttk.Label(control_frame, text="Longitude:").pack(anchor="w")
        self.longitude_entry = ttk.Entry(control_frame)
        self.longitude_entry.pack(fill="x", pady=5)

        ttk.Button(
            control_frame,
            text="Find Nearest Pharmacy",
            command=self.search_pharmacy,
        ).pack(fill="x", pady=15)

        ttk.Separator(control_frame, orient="horizontal").pack(
            fill="x", pady=10
        )

        self.result_label = ttk.Label(
            control_frame,
            text="Select a location on the map\nor enter coordinates.",
            wraplength=250,
            justify="left",
        )
        self.result_label.pack(anchor="w", pady=10)

        self.count_label = ttk.Label(
            control_frame,
            text=f"Loaded pharmacies: {len(self.pharmacies)}",
        )
        self.count_label.pack(anchor="w", pady=10)

    def on_map_click(self, coordinates: tuple[float, float]) -> None:
        """Copy clicked map coordinates into the input fields."""
        latitude, longitude = coordinates

        self.latitude_entry.delete(0, tk.END)
        self.latitude_entry.insert(0, str(latitude))
        self.longitude_entry.delete(0, tk.END)
        self.longitude_entry.insert(0, str(longitude))

        # Remove previous search markers when a new point is selected.
        self.map_widget.delete_all_marker()
        self.user_marker = None
        self.pharmacy_marker = None
        self.result_label.config(
            text="Location selected. Click Find Nearest Pharmacy."
        )

    def search_pharmacy(self) -> None:
        """Validate the entered location and search for the nearest pharmacy."""
        try:
            latitude = float(self.latitude_entry.get())
            longitude = float(self.longitude_entry.get())
        except ValueError:
            messagebox.showerror(
                "Invalid Coordinates",
                "Please enter numeric latitude and longitude values.",
                parent=self.root,
            )
            return

        if not -90 <= latitude <= 90 or not -180 <= longitude <= 180:
            messagebox.showerror(
                "Invalid Coordinates",
                "Latitude must be between -90 and 90, and longitude "
                "must be between -180 and 180.",
                parent=self.root,
            )
            return

        if not is_inside_country(latitude, longitude, self.iran_boundary):
            messagebox.showwarning(
                "Location Outside Iran",
                "The selected location is outside Iran.",
                parent=self.root,
            )
            return

        nearest_pharmacy, distance = find_nearest_pharmacy(
            latitude,
            longitude,
            self.pharmacies,
        )

        if nearest_pharmacy is None or distance is None:
            messagebox.showerror(
                "No Pharmacy Found",
                "No pharmacy records are available.",
                parent=self.root,
            )
            return

        self.show_result(latitude, longitude, nearest_pharmacy, distance)

    def show_result(
        self,
        user_lat: float,
        user_lon: float,
        pharmacy: Pharmacy,
        distance: float,
    ) -> None:
        """Display the nearest pharmacy and fit both locations in the map."""
        self.map_widget.delete_all_marker()

        self.user_marker = self.map_widget.set_marker(
            user_lat,
            user_lon,
            text="Your Location",
        )

        pharmacy_name = pharmacy.name or "Unnamed Pharmacy"
        self.pharmacy_marker = self.map_widget.set_marker(
            pharmacy.latitude,
            pharmacy.longitude,
            text=pharmacy_name,
        )

        result = (
            f"Nearest Pharmacy:\n{pharmacy_name}\n\n"
            f"OSM ID: {pharmacy.osm_id}\n"
            f"Distance: {distance * 1000:.2f} meters\n"
            f"Status: {pharmacy.status}\n"
            f"Latitude: {pharmacy.latitude}\n"
            f"Longitude: {pharmacy.longitude}"
        )
        self.result_label.config(text=result)

        # Fit the map to the smallest bounding box containing both points.
        north = max(user_lat, pharmacy.latitude)
        south = min(user_lat, pharmacy.latitude)
        west = min(user_lon, pharmacy.longitude)
        east = max(user_lon, pharmacy.longitude)

        # Avoid an excessively close zoom when both points are nearly identical.
        min_span = 0.01
        if north - south < min_span:
            center_lat = (north + south) / 2
            north = center_lat + min_span / 2
            south = center_lat - min_span / 2
        if east - west < min_span:
            center_lon = (east + west) / 2
            west = center_lon - min_span / 2
            east = center_lon + min_span / 2

        self.map_widget.fit_bounding_box(
            (north, west),
            (south, east),
        )


def main() -> None:
    """Start the Tkinter application."""
    root = tk.Tk()
    PharmacyFinderApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
