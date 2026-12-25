
import torch
from PIL import Image, UnidentifiedImageError


class MaterialDetector:

    def __init__(self, model_manager):

        self.model = model_manager.model
        self.processor = model_manager.processor
        self.device = model_manager.device

        self.UNKNOWN_THRESHOLD = 0.20
        self.MINIMUM_CONFIDENCE = 0.25

        self.material_prompts = {

            "Cotton": [
                "a clothing garment made from natural cotton fabric",
                "a cotton shirt with a matte woven fabric surface",
                "a soft breathable cotton t-shirt",
                "a cotton dress with visible natural textile texture",
                "a close up photograph of cotton fabric fibres"
            ],

            "Denim": [
                "a garment made from thick denim fabric",
                "blue denim jeans with visible diagonal twill weave",
                "a denim jacket with characteristic denim texture",
                "heavy cotton denim trousers",
                "a close up photograph of denim textile"
            ],

            "Wool": [
                "a garment made from natural wool fibres",
                "a knitted wool sweater with visible fibres",
                "a warm wool coat with a thick fuzzy texture",
                "a winter garment made from wool fabric",
                "a close up photograph of wool textile"
            ],

            "Silk": [
                "a garment made from smooth natural silk fabric",
                "a silk dress with a delicate flowing appearance",
                "a silk saree with a smooth lustrous surface",
                "lightweight silk clothing with a natural sheen",
                "a close up photograph of silk fabric"
            ],

            "Polyester": [
                "a garment made from synthetic polyester fabric",
                "a polyester t-shirt with a smooth surface",
                "a lightweight polyester sportswear garment",
                "a polyester dress made from synthetic textile",
                "a close up photograph of polyester fabric"
            ],

            "Linen": [
                "a garment made from natural linen textile",
                "a linen shirt with a slightly coarse woven texture",
                "a breathable linen dress with visible natural fibres",
                "a lightweight linen kurta with a matte surface",
                "a close up photograph of linen fabric with irregular fibres"
            ],

            "Leather": [
                "a garment made from genuine leather material",
                "a leather jacket with visible natural grain",
                "a clothing item made from leather",
                "a leather garment with a smooth textured surface",
                "a close up photograph of leather material"
            ],

            "Nylon": [
                "a garment made from synthetic nylon fabric",
                "a lightweight nylon sportswear garment",
                "a nylon windbreaker with a smooth synthetic surface",
                "a nylon athletic jacket",
                "a close up photograph of nylon textile"
            ],

            "Fleece": [
                "a garment made from soft fleece fabric",
                "a fleece jacket with a fuzzy brushed surface",
                "a warm fleece sweatshirt",
                "a winter garment made from thick fleece",
                "a close up photograph of fleece textile"
            ]
        }

        self.materials = list(self.material_prompts.keys())

        self.all_prompts = []
        self.material_indices = {}

        for material, prompts in self.material_prompts.items():

            start = len(self.all_prompts)

            self.all_prompts.extend(prompts)

            end = len(self.all_prompts)

            self.material_indices[material] = list(
                range(start, end)
            )

        # Cache material text embeddings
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
                text_features = (
                    text_outputs.last_hidden_state[:, 0, :]
                )

            self.text_features = torch.nn.functional.normalize(
                text_features,
                p=2,
                dim=-1
            )

        print("Optimized Material Detector Connected!")
        print("Material Detector Version: 2.0")
        print("Material categories:", len(self.materials))
        print("Cached material prompts:", len(self.all_prompts))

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

                similarities = image_features @ self.text_features.T

                if hasattr(self.model, "logit_scale"):
                    similarities = (
                        similarities * self.model.logit_scale.exp()
                    )

                prompt_scores = similarities[0]

                material_scores = []

                for material in self.materials:

                    indices = self.material_indices[material]

                    scores = prompt_scores[indices]

                    # Combine average and strongest prompt
                    combined_score = (
                        0.70 * scores.mean()
                        + 0.30 * scores.max()
                    )

                    material_scores.append(combined_score)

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

                second_score = (
                    values[1].item()
                    if len(values) > 1
                    else 0.0
                )

                # Diagnostic output
                print("\n========== MATERIAL DIAGNOSTICS ==========")

                for score, index in zip(values[:5], indices[:5]):

                    material = self.materials[index.item()]

                    print(
                        f"{material}: {score.item() * 100:.2f}%"
                    )

                print("==========================================\n")

                # Avoid unreliable predictions
                if (
                    best_score < self.MINIMUM_CONFIDENCE
                    or (
                        best_score < self.UNKNOWN_THRESHOLD
                        and best_score - second_score < 0.02
                    )
                ):

                    return [{
                        "material": "Unknown",
                        "match_score": round(
                            best_score * 100, 2
                        )
                    }]

                results = []

                for score, index in zip(values, indices):

                    material = self.materials[index.item()]

                    results.append({
                        "material": material,
                        "match_score": round(
                            score.item() * 100, 2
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
