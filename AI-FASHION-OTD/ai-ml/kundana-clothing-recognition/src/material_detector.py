
import torch
from PIL import Image, UnidentifiedImageError


class MaterialDetector:

    def __init__(self, model_manager):

        self.model = model_manager.model
        self.processor = model_manager.processor
        self.device = model_manager.device

        self.UNKNOWN_THRESHOLD = 0.18

        self.material_prompts = {

            "Cotton": [
                "a clothing garment made from cotton fabric",
                "a soft breathable cotton shirt or garment",
                "natural cotton textile with a matte surface",
                "a garment with visible cotton fabric texture",
                "a close up photograph of woven cotton clothing"
            ],

            "Denim": [
                "a garment made from blue denim fabric",
                "a pair of jeans made from denim textile",
                "thick cotton denim with a diagonal twill weave",
                "a denim jacket or denim trousers",
                "a close up photograph of denim fabric texture"
            ],

            "Wool": [
                "a garment made from natural wool fabric",
                "a warm wool sweater with visible wool fibres",
                "a knitted wool clothing item",
                "a thick wool coat or winter garment",
                "a close up photograph of wool textile"
            ],

            "Silk": [
                "a garment made from silk fabric",
                "a smooth silk dress with a soft natural sheen",
                "lightweight silk textile with a flowing appearance",
                "a traditional silk saree fabric",
                "a close up photograph of smooth silk material"
            ],

            "Polyester": [
                "a garment made from polyester synthetic fabric",
                "a lightweight polyester clothing item",
                "synthetic polyester textile with a smooth surface",
                "a polyester sportswear garment",
                "a close up photograph of polyester fabric"
            ],

            "Linen": [
                "a garment made from natural linen fabric",
                "a breathable linen shirt with a slightly textured surface",
                "linen textile with visible natural fibres",
                "a lightweight linen kurta or dress",
                "a close up photograph of woven linen material"
            ],

            "Leather": [
                "a garment made from genuine leather",
                "a leather jacket with a smooth textured surface",
                "a clothing item made from leather material",
                "a garment with visible leather grain",
                "a close up photograph of leather texture"
            ],

            "Nylon": [
                "a garment made from nylon synthetic fabric",
                "a lightweight nylon sportswear garment",
                "smooth nylon textile with a synthetic appearance",
                "a nylon windbreaker or athletic jacket",
                "a close up photograph of nylon fabric"
            ],

            "Fleece": [
                "a garment made from soft fleece fabric",
                "a warm fleece jacket with a fuzzy surface",
                "a soft brushed fleece sweatshirt",
                "a thick winter fleece clothing item",
                "a close up photograph of fleece textile"
            ],

            "Unknown": [
                "a clothing item whose fabric material is unclear",
                "a garment with an unidentifiable fabric texture",
                "a clothing photograph where the material cannot be determined",
                "an unclear fabric surface with no identifiable material"
            ]
        }

        self.materials = list(self.material_prompts.keys())

        # Prepare flattened prompt list
        self.all_prompts = []

        self.prompt_counts = {}

        for material, prompts in self.material_prompts.items():

            self.prompt_counts[material] = len(prompts)

            self.all_prompts.extend(prompts)

        # Cache material text embeddings once
        text_inputs = self.processor(
            text=self.all_prompts,
            return_tensors="pt",
            padding=True,
            truncation=True
        )

        text_inputs = {
            key: value.to(self.device)
            for key, value in text_inputs.items()
        }

        with torch.inference_mode():

            text_outputs = self.model.get_text_features(
                **text_inputs
            )

            if hasattr(text_outputs, "text_embeds"):
                text_features = text_outputs.text_embeds

            elif isinstance(text_outputs, torch.Tensor):
                text_features = text_outputs

            elif hasattr(text_outputs, "pooler_output"):
                text_features = text_outputs.pooler_output

            else:
                text_features = text_outputs.last_hidden_state[:, 0, :]

            self.text_features = torch.nn.functional.normalize(
                text_features,
                p=2,
                dim=-1
            )

        # Store indices for each material
        self.material_indices = {}

        current_index = 0

        for material in self.materials:

            count = self.prompt_counts[material]

            self.material_indices[material] = list(
                range(current_index, current_index + count)
            )

            current_index += count

        print("Optimized Material Detector Connected!")

    # --------------------------------------------------
    # MATERIAL DETECTION
    # --------------------------------------------------

    def detect_material(self, image_path, top_k=3):

        try:

            top_k = max(1, int(top_k))

            with Image.open(image_path) as image:
                image = image.convert("RGB")

                inputs = self.processor(
                    images=image,
                    return_tensors="pt"
                )

            inputs = {
                key: value.to(self.device)
                for key, value in inputs.items()
            }

            with torch.inference_mode():

                image_outputs = self.model.get_image_features(
                    **inputs
                )

                if hasattr(image_outputs, "image_embeds"):
                    image_features = image_outputs.image_embeds

                elif isinstance(image_outputs, torch.Tensor):
                    image_features = image_outputs

                elif hasattr(image_outputs, "pooler_output"):
                    image_features = image_outputs.pooler_output

                else:
                    image_features = (
                        image_outputs.last_hidden_state[:, 0, :]
                    )

                image_features = torch.nn.functional.normalize(
                    image_features,
                    p=2,
                    dim=-1
                )

                # Compare image embedding with cached text embeddings
                similarities = image_features @ self.text_features.T

                if hasattr(self.model, "logit_scale"):
                    similarities = (
                        similarities * self.model.logit_scale.exp()
                    )

                prompt_scores = similarities[0]

                # Average prompt scores for each material
                material_scores = []

                for material in self.materials:

                    indices = self.material_indices[material]

                    score = prompt_scores[indices].mean()

                    material_scores.append(score)

                material_scores = torch.stack(material_scores)

                probabilities = torch.softmax(
                    material_scores,
                    dim=0
                )

                values, indices = torch.sort(
                    probabilities,
                    descending=True
                )

                best_index = indices[0].item()

                best_material = self.materials[best_index]

                best_score = values[0].item()

                # Return Unknown if the prediction is uncertain
                if (
                    best_material == "Unknown"
                    or best_score < self.UNKNOWN_THRESHOLD
                ):

                    unknown_score = probabilities[
                        self.materials.index("Unknown")
                    ].item()

                    return [{
                        "material": "Unknown",
                        "match_score": round(
                            unknown_score * 100,
                            2
                        )
                    }]

                results = []

                for score, index in zip(values, indices):

                    material = self.materials[index.item()]

                    if material == "Unknown":
                        continue

                    results.append({
                        "material": material,
                        "match_score": round(
                            score.item() * 100,
                            2
                        )
                    })

                return results[:min(top_k, len(results))]

        except (UnidentifiedImageError, OSError) as error:

            raise ValueError(
                f"Could not read clothing image: {str(error)}"
            )

        except Exception as error:

            raise RuntimeError(
                f"Material detection failed: {str(error)}"
            )
