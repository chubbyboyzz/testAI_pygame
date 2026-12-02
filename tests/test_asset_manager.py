import importlib.util
import tempfile
import unittest
from pathlib import Path


class AssetManagerFallbackTests(unittest.TestCase):
    def test_missing_and_corrupt_images_return_visible_fallbacks(self) -> None:
        module_spec = importlib.util.find_spec("systems.asset_manager")
        self.assertIsNotNone(module_spec, "systems.asset_manager must be implemented")

        from systems.asset_manager import AssetManager
        import pygame

        with tempfile.TemporaryDirectory() as temporary_directory:
            project_root = Path(temporary_directory)
            assets_directory = project_root / "assets"
            assets_directory.mkdir()
            (assets_directory / "corrupt.png").write_bytes(b"not a PNG image")

            unrelated_directory = assets_directory / "other"
            unrelated_directory.mkdir()
            unrelated_image = pygame.Surface((1, 1))
            unrelated_image.fill((1, 2, 3))
            pygame.image.save(
                unrelated_image, str(unrelated_directory / "missing.png")
            )

            manager = AssetManager(project_root)
            for name in ("not_found/missing.png", "corrupt.png"):
                with self.subTest(name=name):
                    image = manager.get_static(name, (16, 12))

                    self.assertIsInstance(image, pygame.Surface)
                    self.assertEqual(image.get_size(), (16, 12))
                    self.assertGreater(image.get_at((8, 6)).a, 0)
                    self.assertNotEqual(image.get_at((8, 6)), pygame.Color(1, 2, 3))


if __name__ == "__main__":
    unittest.main()
