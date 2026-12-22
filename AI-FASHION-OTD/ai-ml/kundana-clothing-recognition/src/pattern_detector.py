
import torch
from PIL import Image, UnidentifiedImageError


class PatternDetector:

    def __init__(self, model_manager):

        self.model = model_manager.model
        self.processor = model_manager.processor
        self.device = model_manager.device

        self.pattern_prompts = {

            "Plain": [
                "a plain solid color clothing item without prints",
                "a garment made from simple unpatterned fabric"
            ],

            "Floral Patterned": [
                "clothing fabric covered with flowers and leaves",
                "a garment featuring floral prints"
            ],

            "Striped": [
                "a garment with horizontal or vertical stripes",
                "fabric featuring repeated parallel lines"
            ],

            "Checked": [
                "a garment with a checked or plaid pattern",
                "fabric featuring a grid of squares"
            ],

            "Polka Dot": [
                "clothing featuring repeated round dots",
                "a garment with a polka dot pattern"
            ],

            "Printed": [
                "a garment featuring decorative printed designs",
                "clothing with graphic prints and motifs"
            ],

            "Geometric Patterned": [
                "clothing featuring geometric shapes and designs",
                "fabric with repeated triangles, squares and diamonds"
            ],

            "Abstract Patterned": [
                "a garment featuring abstract artistic patterns",
                "fabric with irregular artistic shapes and prints"
            ]
        }

        self.pattern_names = list(self.pattern_prompts.keys())

        self.all_prompts = [
            prompt
            for prompts in self.pattern_prompts.values()
            for prompt in prompts
        ]

        # Prepare text inputs once.
        self.text_inputs = self.processor(
            text=self.all_prompts,
            return_tensors="pt",
            padding=True,
            truncation=True
        )

        self.text_inputs = {
            key: value.to(self.device)
            for key, value in self.text_inputs.items()
        }

        # Cache text embeddings.
        self.model.eval()

        with torch.inference_mode():

            text_output = self.model.get_text_features(
                **self.text_inputs
            )

            if isinstance(text_output, torch.Tensor):

                self.text_features = text_output

            elif hasattr(text_output, "text_embeds"):

                self.text_features = text_output.text_embeds

            elif hasattr(text_output, "pooler_output"):

                self.text_features = text_output.pooler_output

            elif hasattr(text_output, "last_hidden_state"):

                self.text_features = text_output.last_hidden_state[:, 0, :]

            else:

                raise TypeError(
                    f"Unsupported text feature output: {type(text_output)}"
                )

            self.text_features = torch.nn.functional.normalize(
                self.text_features,
                dim=-1
            )

        print("Optimized Pattern Detector Connected!")

    # --------------------------------------------------
    # PATTERN DETECTION
    # --------------------------------------------------

    def detect_pattern(self, image_path):

        try:

            with Image.open(image_path) as img:
                image = img.convert("RGB")

            image_inputs = self.processor(
                images=image,
                return_tensors="pt"
            )

            image_inputs = {
                key: value.to(self.device)
                for key, value in image_inputs.items()
            }

            with torch.inference_mode():

                image_output = self.model.get_image_features(
                    **image_inputs
                )

                if isinstance(image_output, torch.Tensor):

                    image_features = image_output

                elif hasattr(image_output, "image_embeds"):

                    image_features = image_output.image_embeds

                elif hasattr(image_output, "pooler_output"):

                    image_features = image_output.pooler_output

                elif hasattr(image_output, "last_hidden_state"):

                    image_features = image_output.last_hidden_state[:, 0, :]

                else:

                    raise TypeError(
                        f"Unsupported image feature output: {type(image_output)}"
                    )

                image_features = torch.nn.functional.normalize(
                    image_features,
                    dim=-1
                )

                # Calculate cosine similarity.
                similarities = (
                    image_features @ self.text_features.T
                )

                # Apply learned CLIP logit scale when available.
                if hasattr(self.model, "logit_scale"):

                    similarities = (
                        similarities * self.model.logit_scale.exp()
                    )

                similarities = similarities[0]

                # Average the two prompts per pattern.
                pattern_scores = []

                for index in range(len(self.pattern_names)):

                    start = index * 2
                    end = start + 2

                    score = similarities[start:end].mean()

                    pattern_scores.append(score)

                pattern_scores = torch.stack(pattern_scores)

                probabilities = torch.softmax(
                    pattern_scores,
                    dim=0
                )

                best_index = torch.argmax(probabilities).item()

                best_pattern = self.pattern_names[best_index]

                confidence = probabilities[best_index].item() * 100

            return {
                "pattern": best_pattern,
                "match_score": round(confidence, 2)
            }

        except (UnidentifiedImageError, OSError) as error:

            raise ValueError(
                f"Could not read clothing image: {str(error)}"
            )

        except Exception as error:

            raise RuntimeError(
                f"Pattern detection failed: {str(error)}"
            )
