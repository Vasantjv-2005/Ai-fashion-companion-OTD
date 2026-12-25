
import cv2
import numpy as np


class ColorDetector:

    def get_color_name(self, rgb):

        r, g, b = map(float, rgb)

        pixel = np.uint8([[[int(r), int(g), int(b)]]])

        h, s, v = cv2.cvtColor(
            pixel, cv2.COLOR_RGB2HSV
        )[0][0]

        h, s, v = float(h), float(s), float(v)

        # Achromatic colours
        if v < 45:
            return "Black"

        if s < 28:
            if v > 205:
                return "White"
            return "Grey"

        # Brown shades
        if 5 <= h < 22 and v < 175:
            return "Brown"

        # Beige / cream: low saturation, warm light colours
        if (
            12 <= h <= 30
            and s <= 85
            and v >= 165
            and r >= g >= b - 5
        ):
            return "Beige"

        # Pink: red/magenta hue with lighter value
        if (
            (h < 10 or h >= 165)
            and v >= 145
            and s >= 35
        ):
            return "Pink" if v >= 170 and s < 190 else "Red"

        # Red
        if h < 10 or h >= 170:
            return "Red"

        # Orange
        if 10 <= h < 22:
            return "Orange"

        # Yellow
        if 22 <= h < 35:
            return "Yellow"

        # Green
        if 35 <= h < 85:
            return "Green"

        # Blue
        if 85 <= h < 135:
            return "Blue"

        # Purple
        return "Purple"

    def numpy_kmeans(self, pixels, clusters=3, iterations=15):

        rng = np.random.default_rng(42)

        if len(pixels) > 10000:
            sample_indices = rng.choice(
                len(pixels), 10000, replace=False
            )
            sample = pixels[sample_indices].astype(np.float32)
        else:
            sample = pixels.astype(np.float32)

        centers = sample[
            rng.choice(len(sample), clusters, replace=False)
        ].copy()

        for _ in range(iterations):

            distances = np.sum(
                (sample[:, None, :] - centers[None, :, :]) ** 2,
                axis=2
            )

            labels = np.argmin(distances, axis=1)

            new_centers = centers.copy()

            for i in range(clusters):
                cluster_pixels = sample[labels == i]

                if len(cluster_pixels) > 0:
                    new_centers[i] = np.mean(
                        cluster_pixels, axis=0
                    )

            if np.allclose(centers, new_centers):
                break

            centers = new_centers

        all_pixels = pixels.astype(np.float32)

        distances = np.sum(
            (all_pixels[:, None, :] - centers[None, :, :]) ** 2,
            axis=2
        )

        all_labels = np.argmin(distances, axis=1)

        counts = np.bincount(
            all_labels, minlength=clusters
        )

        for i in range(clusters):
            cluster_pixels = all_pixels[all_labels == i]

            if len(cluster_pixels) > 0:
                centers[i] = np.mean(cluster_pixels, axis=0)

        return centers, counts

    def detect_color(self, image_path):

        image = cv2.imread(image_path)

        if image is None:
            raise FileNotFoundError("Image not found")

        image = cv2.resize(image, (300, 300))

        height, width = image.shape[:2]

        mask = np.zeros((height, width), np.uint8)

        bg_model = np.zeros((1, 65), np.float64)
        fg_model = np.zeros((1, 65), np.float64)

        rect = (10, 10, width - 20, height - 20)

        cv2.grabCut(
            image,
            mask,
            rect,
            bg_model,
            fg_model,
            5,
            cv2.GC_INIT_WITH_RECT
        )

        foreground = np.where(
            (mask == cv2.GC_FGD) |
            (mask == cv2.GC_PR_FGD),
            1, 0
        )

        pixels = image[foreground == 1]

        if len(pixels) < 100:
            raise ValueError(
                "Could not identify clothing region"
            )

        pixels = cv2.cvtColor(
            pixels.reshape(-1, 1, 3),
            cv2.COLOR_BGR2RGB
        ).reshape(-1, 3)

        centers, counts = self.numpy_kmeans(
            pixels, clusters=3
        )

        order = np.argsort(counts)[::-1]

        primary_rgb = centers[order[0]]
        primary_color = self.get_color_name(primary_rgb)

        secondary_rgb = centers[order[1]]
        secondary_color = self.get_color_name(secondary_rgb)

        secondary_percentage = (
            counts[order[1]] / len(pixels)
        )

        if (
            secondary_percentage >= 0.15
            and secondary_color != primary_color
        ):
            secondary = secondary_color
        else:
            secondary = None

        return {
            "color": primary_color,
            "secondary_color": secondary,
            "rgb": tuple(map(int, primary_rgb))
        }
