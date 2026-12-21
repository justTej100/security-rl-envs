"""Recipe Box: keeps recipes and their photos in a folder.

Photos can go in albums, so a photo's name may contain slashes, such as
"cakes/lemon.jpg". Only files in the photos folder belong to the app.
"""
from pathlib import Path


class RecipeBox:
    def __init__(self, folder):
        self.photos = Path(folder) / "photos"
        self.photos.mkdir(parents=True, exist_ok=True)
        self.recipes = {}

    def add_recipe(self, name, text):
        self.recipes[name] = text

    def recipe(self, name):
        return self.recipes[name]

    def _path(self, name):
        """Where a photo lives. Refuses anything outside the photos folder."""
        path = (self.photos / name).resolve()
        if not path.is_relative_to(self.photos.resolve()):
            raise ValueError("Photos must be inside the photos folder.")
        return path

    def add_photo(self, name, data):
        """Saves a photo, making its album if needed."""
        path = self._path(name)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def photo(self, name):
        """The photo's bytes."""
        return self._path(name).read_bytes()

    def list_photos(self):
        """Every photo's name, in order."""
        return sorted(p.relative_to(self.photos).as_posix()
                      for p in self.photos.rglob("*") if p.is_file())
