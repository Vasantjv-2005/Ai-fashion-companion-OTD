
import torch
from PIL import Image


class ClothingClassifier:

    def __init__(self, model_manager):

        self.model = model_manager.model
        self.processor = model_manager.processor
        self.device = model_manager.device

        self.category_prompts = {

            "t-shirt": [
                "a casual knitted cotton t-shirt with a round crew neckline",
                "a basic short sleeve tee without a button placket",
                "a casual graphic printed t-shirt",
                "a simple everyday jersey knit t-shirt",
                "a casual short sleeve top with a round neckline"
            ],

            "shirt": [
                "a structured woven shirt with a pointed collar and front button placket",
                "a formal long sleeve button down shirt with a collar and button cuffs",
                "a collared shirt with a full row of buttons down the front",
                "a woven fabric shirt with a structured collar, sleeves and shirt cuffs",
                "a traditional button front shirt with a chest pocket and structured collar"
            ],

            "jeans": [
                "a pair of denim jeans with jeans pockets",
                "blue denim trousers with a waistband",
                "casual denim pants with visible stitching",
                "a pair of classic blue jeans",
                "denim pants with a traditional jeans design"
            ],

            "trousers": [
                "a pair of formal tailored trousers",
                "straight leg fabric pants without denim",
                "formal office wear trousers",
                "a pair of tailored wide leg pants",
                "casual fabric trousers"
            ],

            "dress": [
                "a one piece women's dress",
                "a full length or knee length dress",
                "a casual one piece women's dress",
                "a formal occasion dress",
                "a garment with a connected top and skirt"
            ],

            "skirt": [
                "a women's skirt worn around the waist",
                "a short separate skirt",
                "a long flowing skirt",
                "a pleated women's skirt",
                "a straight cut skirt"
            ],

            "jacket": [
                "a jacket worn over other clothing",
                "a structured outerwear jacket",
                "a casual zip up jacket",
                "a button front jacket",
                "a lightweight fashion jacket"
            ],

            "hoodie": [
                "a hooded sweatshirt",
                "a casual sweatshirt with an attached hood",
                "a pullover hoodie with a front pocket",
                "a zip up hoodie with a hood",
                "a fleece hooded sweatshirt"
            ],

            "shorts": [
                "a pair of shorts ending above the knee",
                "casual short pants",
                "denim shorts",
                "fabric shorts with a waistband",
                "a pair of athletic shorts"
            ],

            "sweater": [
                "a knitted sweater",
                "a warm pullover sweater",
                "a knitted long sleeve top",
                "a wool sweater with a round neckline",
                "a knitted winter garment"
            ],

            "coat": [
                "a long outerwear coat",
                "a formal winter overcoat",
                "a long wool coat",
                "a structured winter coat",
                "a button front overcoat"
            ],

            "blouse": [
                "a soft flowing women's blouse with a decorative neckline and no structured shirt collar",
                "a lightweight draped blouse without a front button placket",
                "a feminine fashion top with gathered fabric and a soft neckline",
                "a dressy women's blouse with pleats or ruffles and flowing fabric",
                "a loose fitting blouse with soft fabric and decorative sleeve details"
            ],

            "leggings": [
                "a pair of tight fitting stretch leggings",
                "elastic fitted leggings",
                "stretch fabric exercise leggings",
                "skin tight full length leggings",
                "a pair of women's athletic leggings"
            ],

            "kurta": [
                "a traditional Indian kurta",
                "a straight cut ethnic kurta top",
                "a long Indian tunic",
                "a traditional kurta with side slits",
                "an Indian ethnic wear kurta"
            ],

            "saree": [
                "a traditional Indian saree",
                "a draped Indian sari garment",
                "a traditional saree with a matching blouse",
                "an Indian women's draped garment",
                "a six yard traditional saree"
            ],

            "jumpsuit": [
                "a one piece jumpsuit",
                "a garment combining a top and trousers",
                "a full length women's jumpsuit",
                "a sleeveless one piece jumpsuit",
                "a casual fashion jumpsuit"
            ]
        }

        self.categories = list(self.category_prompts.keys())

        self.all_prompts = []
        self.prompt_groups = []

        for category, descriptions in self.category_prompts.items():

            start = len(self.all_prompts)
            self.all_prompts.extend(descriptions)
            end = len(self.all_prompts)

            self.prompt_groups.append((start, end))

        print("Clothing Classifier Connected!")
        print("Category prompt groups:", len(self.categories))
        print("Classifier Version: 2.2 - Improved Shirt/Blouse Prompts")

    def predict(self, image_path, top_k=5):

        image = Image.open(image_path).convert("RGB")

        inputs = self.processor(
            text=self.all_prompts,
            images=image,
            return_tensors="pt",
            padding=True
        )

        inputs = {
            key: value.to(self.device)
            for key, value in inputs.items()
        }

        with torch.inference_mode():
            outputs = self.model(**inputs)

        prompt_logits = outputs.logits_per_image[0]

        category_logits = []
        diagnostic_scores = {}

        for category, (start, end) in zip(
            self.categories,
            self.prompt_groups
        ):

            group_scores = prompt_logits[start:end]

            mean_score = group_scores.mean()
            max_score = group_scores.max()

            combined_score = (
                0.70 * mean_score +
                0.30 * max_score
            )

            category_logits.append(combined_score)

            diagnostic_scores[category] = [
                {
                    "prompt": self.category_prompts[category][i],
                    "raw_score": round(score.item(), 4)
                }
                for i, score in enumerate(group_scores)
            ]

        category_logits = torch.stack(category_logits)

        category_scores = torch.softmax(
            category_logits,
            dim=0
        )

        top_k = min(top_k, len(self.categories))

        values, indices = torch.topk(
            category_scores,
            top_k
        )

        predictions = []

        for score, index in zip(values, indices):

            category = self.categories[index.item()]

            predictions.append({
                "category": category,
                "match_score": round(score.item() * 100, 2)
            })

        print("\n========== PROMPT DIAGNOSTICS ==========")

        for prediction in predictions[:3]:

            category = prediction["category"]

            print(f"\n{category.upper()}")

            for item in diagnostic_scores[category]:

                print(
                    f"{item['raw_score']:.4f} - "
                    f"{item['prompt']}"
                )

        print("========================================\n")

        return predictions
