
import torch
from PIL import Image


class StyleDetector:

    def __init__(self, model_manager):

        self.model = model_manager.model
        self.processor = model_manager.processor
        self.device = model_manager.device

        self.style_prompts = {

            "Casual": [
                "casual everyday clothing",
                "comfortable relaxed daily outfit",
                "simple casual fashion clothing"
            ],

            "Formal": [
                "formal professional office clothing",
                "elegant formal business attire",
                "professional corporate outfit"
            ],

            "Party Wear": [
                "glamorous party wear outfit",
                "stylish evening party clothing",
                "fashionable celebration outfit"
            ],

            "Ethnic": [
                "Indian ethnic fashion outfit",
                "Indian kurta and ethnic wear",
                "Indian traditional ethnic clothing"
            ],

            "Sportswear": [
                "athletic sportswear clothing",
                "gym and workout outfit",
                "fitness training clothing"
            ],

            "Streetwear": [
                "modern urban streetwear fashion",
                "trendy street style clothing",
                "oversized urban casual outfit"
            ],

            "Business Casual": [
                "smart business casual clothing",
                "semi formal office outfit",
                "professional smart casual fashion"
            ],

            "Traditional": [
                "traditional Indian cultural clothing",
                "Indian festive traditional attire",
                "traditional ceremonial outfit"
            ]
        }

        # Category-specific prompt descriptions
        self.category_prompts = {

            "Jeans": {
                "Casual": [
                    "casual blue denim jeans for everyday wear",
                    "relaxed jeans outfit"
                ],
                "Formal": [
                    "neat dark denim jeans for smart office casual wear"
                ],
                "Party Wear": [
                    "stylish fashionable jeans for a party"
                ],
                "Streetwear": [
                    "trendy streetwear denim jeans"
                ]
            },

            "Trousers": {
                "Formal": [
                    "formal tailored trousers",
                    "professional office trousers"
                ],
                "Business Casual": [
                    "smart casual trousers"
                ],
                "Casual": [
                    "comfortable casual trousers"
                ]
            },

            "Saree": {
                "Ethnic": [
                    "Indian ethnic saree",
                    "traditional Indian saree"
                ],
                "Traditional": [
                    "traditional ceremonial Indian saree"
                ],
                "Party Wear": [
                    "glamorous party wear saree"
                ]
            },

            "Kurta": {
                "Ethnic": [
                    "Indian ethnic kurta",
                    "casual Indian kurta"
                ],
                "Traditional": [
                    "traditional Indian kurta"
                ],
                "Casual": [
                    "casual everyday kurta"
                ],
                "Party Wear": [
                    "festive party wear kurta"
                ]
            },

            "Blouse": {
                "Ethnic": [
                    "Indian ethnic blouse",
                    "traditional saree blouse"
                ],
                "Traditional": [
                    "traditional Indian blouse"
                ],
                "Party Wear": [
                    "designer party wear blouse"
                ],
                "Casual": [
                    "simple casual blouse"
                ]
            },

            "Dress": {
                "Casual": [
                    "casual everyday dress"
                ],
                "Formal": [
                    "formal professional dress"
                ],
                "Party Wear": [
                    "elegant evening party dress"
                ],
                "Traditional": [
                    "traditional ethnic dress"
                ]
            },

            "Shirt": {
                "Casual": [
                    "casual everyday shirt"
                ],
                "Formal": [
                    "formal office shirt"
                ],
                "Business Casual": [
                    "smart business casual shirt"
                ],
                "Streetwear": [
                    "trendy streetwear shirt"
                ]
            },

            "T-Shirt": {
                "Casual": [
                    "casual everyday t-shirt"
                ],
                "Sportswear": [
                    "athletic sports t-shirt"
                ],
                "Streetwear": [
                    "oversized streetwear t-shirt"
                ]
            }
        }

        # Prepare common prompts and cache their embeddings
        self.common_styles = list(self.style_prompts.keys())

        self.common_prompts = []
        self.common_labels = []

        for style, descriptions in self.style_prompts.items():

            for description in descriptions:
                self.common_prompts.append(description)
                self.common_labels.append(style)

        self.common_text_features = self._encode_text(
            self.common_prompts
        )

        # Cache category-specific text embeddings
        self.category_features = {}

        for category, styles in self.category_prompts.items():

            self.category_features[category] = {}

            for style, descriptions in styles.items():

                self.category_features[category][style] = (
                    self._encode_text(descriptions)
                )

        print("Category-Aware Style Detector Connected!")

    def _encode_text(self, prompts):

        text_inputs = self.processor(
            text=prompts,
            return_tensors="pt",
            padding=True
        )

        text_inputs = {
            key: value.to(self.device)
            for key, value in text_inputs.items()
        }

        with torch.inference_mode():

            outputs = self.model.get_text_features(
                **text_inputs
            )

            if hasattr(outputs, "text_embeds"):
                features = outputs.text_embeds

            elif isinstance(outputs, torch.Tensor):
                features = outputs

            elif hasattr(outputs, "pooler_output"):
                features = outputs.pooler_output

            else:
                features = outputs.last_hidden_state[:, 0, :]

            return torch.nn.functional.normalize(
                features,
                p=2,
                dim=-1
            )

    def detect_style(self, image_path, category=None):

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

            outputs = self.model.get_image_features(
                **inputs
            )

            if hasattr(outputs, "image_embeds"):
                image_features = outputs.image_embeds

            elif isinstance(outputs, torch.Tensor):
                image_features = outputs

            elif hasattr(outputs, "pooler_output"):
                image_features = outputs.pooler_output

            else:
                image_features = outputs.last_hidden_state[:, 0, :]

            image_features = torch.nn.functional.normalize(
                image_features,
                p=2,
                dim=-1
            )

            common_similarities = (
                image_features @ self.common_text_features.T
            )[0]

            style_scores = {}

            # Average common prompt scores per style
            for style in self.common_styles:

                indices = [
                    i for i, label in enumerate(self.common_labels)
                    if label == style
                ]

                style_scores[style] = (
                    common_similarities[indices].mean()
                )

            # Add category-specific evidence when available
            if category:

                category_key = category.strip().title()

                if category_key in self.category_features:

                    for style, features in (
                        self.category_features[category_key].items()
                    ):

                        category_score = (
                            image_features @ features.T
                        ).mean()

                        # Blend general and category-specific evidence
                        style_scores[style] = (
                            0.5 * style_scores[style]
                            + 0.5 * category_score
                        )

            scores = torch.stack([
                style_scores[style]
                for style in self.common_styles
            ])

            if hasattr(self.model, "logit_scale"):
                scores = scores * self.model.logit_scale.exp()

            probabilities = torch.softmax(scores, dim=0)

            best_index = torch.argmax(probabilities).item()

            best_style = self.common_styles[best_index]

            return {
                "style": best_style,
                "match_score": round(
                    probabilities[best_index].item() * 100,
                    2
                )
            }
