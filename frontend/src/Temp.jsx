
import React, { useEffect, useMemo, useState } from "react";
import "./App.css";

const API = "http://127.0.0.1:8000";

const CATEGORIES = [
  "Shirt", "T-Shirt", "Top", "Crop Top", "Tank Top", "Blouse",
  "Kurti", "Kurta", "Dress", "Bodycon Dress", "Party Dress",
  "Maxi Dress", "Mini Dress", "Midi Dress", "Gown", "Jumpsuit",
  "Saree", "Lehenga", "Salwar Suit", "Anarkali Dress", "Ethnic Wear",
  "Jeans", "Trousers", "Palazzo Pants", "Leggings", "Shorts",
  "Skirt", "Hoodie", "Sweater", "Cardigan", "Jacket", "Blazer",
  "Coat", "Track Pants", "Shoes", "Sneakers", "Sandals", "Heels",
  "Boots", "Slippers", "Bag", "Handbag", "Scarf", "Watch",
  "Belt", "Cap", "Socks", "Dupatta", "Unknown"
];

const COLORS = [
  "Black", "White", "Grey", "Charcoal Grey", "Light Grey",
  "Red", "Dark Red", "Maroon", "Blue", "Navy Blue", "Sky Blue",
  "Royal Blue", "Green", "Olive Green", "Dark Green", "Mint Green",
  "Yellow", "Mustard Yellow", "Orange", "Pink", "Baby Pink",
  "Hot Pink", "Purple", "Lavender", "Brown", "Dark Brown",
  "Beige", "Cream", "Peach", "Gold", "Silver", "Multicolor",
  "Unknown"
];

const FABRICS = [
  "Cotton", "Silk", "Denim", "Polyester", "Wool", "Linen",
  "Rayon", "Chiffon", "Georgette", "Velvet", "Satin", "Nylon",
  "Leather", "Lace", "Crepe", "Net", "Knitted", "Unknown", "Other"
];

const PATTERNS = [
  "Plain", "Printed", "Floral", "Striped", "Checked",
  "Polka Dot", "Geometric", "Abstract", "Embroidered",
  "Solid", "Graphic", "Traditional", "Unknown", "Other"
];

const DESTINATIONS = [
  "Beach", "College", "Office", "Restaurant", "Shopping Mall",
  "Hill Station", "Park", "Cinema", "Wedding Venue", "Gym",
  "Airport", "Resort", "Cafe", "Temple", "Date Night",
  "Party Venue", "Family Function"
];

const OCCASIONS = [
  "birthday", "party", "date night", "wedding", "reception",
  "family function", "festival", "office", "formal meeting",
  "college", "casual", "shopping", "beach vacation", "travel",
  "dinner", "sports"
];

const WEATHER_OPTIONS = [
  "sunny", "hot", "humid", "rainy",
  "cloudy", "mild", "cold", "windy", "snowy"
];

const MOODS = [
  "confident", "elegant", "casual",
  "relaxed", "bold", "romantic", "minimal"
];

const STYLES = [
  "western", "traditional", "indo-western",
  "streetwear", "minimalist", "casual", "formal"
];

const DEFAULT_PROFILE = {
  preferredStyle: "western",
  bodyShape: "Not specified",
  favoriteColors: [],
  preferredCategories: [],
  comfortPreference: "Comfortable"
};

async function readResponse(response) {
  const data = await response.json().catch(() => ({}));

  if (!response.ok) {
    const detail = data.detail || data.message;

    throw new Error(
      typeof detail === "string"
        ? detail
        : "Something went wrong. Please try again."
    );
  }

  return data;
}

function getImageUrl(path) {
  if (!path) return "";

  if (
    path.startsWith("data:") ||
    path.startsWith("http://") ||
    path.startsWith("https://")
  ) {
    return path;
  }

  return path.startsWith("/")
    ? `${API}${path}`
    : `${API}/${path}`;
}

function App() {
  // IMAGE UPLOAD AND AI ANALYSIS

  const [selectedFile, setSelectedFile] = useState(null);
  const [preview, setPreview] = useState("");
  const [analysis, setAnalysis] = useState(null);
  const [category, setCategory] = useState("Unknown");
  const [color, setColor] = useState("Unknown");
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);

  // DIGITAL CLOSET

  const [closet, setCloset] = useState([]);
  const [closetLoading, setClosetLoading] = useState(true);
  const [closetError, setClosetError] = useState("");

  // SEARCH AND FILTERS

  const [search, setSearch] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("All");
  const [colorFilter, setColorFilter] = useState("All");
  const [fabricFilter, setFabricFilter] = useState("All");
  const [patternFilter, setPatternFilter] = useState("All");

  // EDIT ITEM

  const [editingId, setEditingId] = useState(null);
  const [editCategory, setEditCategory] = useState("Unknown");
  const [editColor, setEditColor] = useState("Unknown");
  const [editFabric, setEditFabric] = useState("Unknown");
  const [editPattern, setEditPattern] = useState("Unknown");
  const [editLoading, setEditLoading] = useState(false);

  // PERSONAL STYLE PROFILE

  const [profile, setProfile] = useState(() => {
    try {
      const savedProfile = localStorage.getItem("otd_style_profile");

      if (savedProfile) {
        return {
          ...DEFAULT_PROFILE,
          ...JSON.parse(savedProfile)
        };
      }
    } catch (error) {
      console.error("Could not load style profile:", error);
    }

    return { ...DEFAULT_PROFILE };
  });

  const [profileOpen, setProfileOpen] = useState(false);

  function updateProfile(field, value) {
    setProfile(previous => ({
      ...previous,
      [field]: value
    }));
  }

  function saveProfile() {
    try {
      localStorage.setItem(
        "otd_style_profile",
        JSON.stringify(profile)
      );

      setStyle(profile.preferredStyle);
      setMessage("Your personal style profile has been saved!");
      setError("");
    } catch {
      setError("Could not save your style profile.");
    }
  }

  // RECOMMENDATION PREFERENCES

  const [destination, setDestination] = useState("");
  const [occasion, setOccasion] = useState("");
  const [customOccasion, setCustomOccasion] = useState("");
  const [weather, setWeather] = useState("sunny");
  const [temperature, setTemperature] = useState("28");
  const [mood, setMood] = useState("confident");

  const [style, setStyle] = useState(() => {
    try {
      const saved = localStorage.getItem("otd_style_profile");

      return saved
        ? JSON.parse(saved).preferredStyle || "western"
        : "western";
    } catch {
      return "western";
    }
  });

  // RECOMMENDATION RESULTS

  const [recommendation, setRecommendation] = useState(null);
  const [recommendationLoading, setRecommendationLoading] = useState(false);
  const [recommendationError, setRecommendationError] = useState("");
  const [variation, setVariation] = useState(0);

  // GENERAL MESSAGES

  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  useEffect(() => {
    loadCloset();
  }, []);

  // LOAD CLOSET

  async function loadCloset() {
    setClosetLoading(true);
    setClosetError("");

    try {
      const response = await fetch(`${API}/clothing-items`);
      const data = await readResponse(response);

      const items = Array.isArray(data)
        ? data
        : Array.isArray(data.items)
          ? data.items
          : [];

      setCloset(items);
    } catch (err) {
      setClosetError(
        err.message || "Could not connect to the backend."
      );
    } finally {
      setClosetLoading(false);
    }
  }

  // SELECT IMAGE

  function handleFileChange(event) {
    const file = event.target.files?.[0];

    setError("");
    setMessage("");
    setAnalysis(null);
    setSelectedFile(null);
    setPreview("");

    if (!file) return;

    const allowedTypes = [
      "image/jpeg",
      "image/png",
      "image/webp"
    ];

    if (!allowedTypes.includes(file.type)) {
      setError("Please upload a JPG, PNG, or WebP image.");
      event.target.value = "";
      return;
    }

    if (file.size > 10 * 1024 * 1024) {
      setError("Image size must be below 10 MB.");
      event.target.value = "";
      return;
    }

    setSelectedFile(file);

    const reader = new FileReader();

    reader.onloadend = () => setPreview(reader.result);

    reader.onerror = () => {
      setError("Could not read the selected image.");
    };

    reader.readAsDataURL(file);
  }

  // ANALYZE IMAGE

  async function analyzeClothing() {
    if (!selectedFile) {
      setError("Please select a clothing image first.");
      return;
    }

    setLoading(true);
    setError("");
    setMessage("");
    setAnalysis(null);

    try {
      const formData = new FormData();
      formData.append("file", selectedFile);

      const response = await fetch(`${API}/analyze-clothing`, {
        method: "POST",
        body: formData
      });

      const data = await readResponse(response);
      const result = data.analysis || data;

      setAnalysis(result);
      setCategory(result.category || "Unknown");
      setColor(result.color || "Unknown");

      setMessage(
        "Image analyzed. Review the predicted category and colour before saving."
      );
    } catch (err) {
      setError(err.message || "Could not analyze the image.");
    } finally {
      setLoading(false);
    }
  }

  // SAVE TO CLOSET

  async function saveToCloset() {
    if (!preview || !analysis) {
      setError("Please analyze an image before saving.");
      return;
    }

    setSaving(true);
    setError("");
    setMessage("");

    try {
      const attributes = analysis.attributes || {};

      const response = await fetch(`${API}/clothing-items`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json"
        },
        body: JSON.stringify({
          category,
          color,
          fabric: attributes.material || "Unknown",
          pattern: attributes.pattern || "Unknown",
          confidence: analysis.confidence ?? null,
          image_path: preview
        })
      });

      await readResponse(response);

      setMessage("Clothing item saved to your Digital Closet.");

      setSelectedFile(null);
      setPreview("");
      setAnalysis(null);

      const fileInput = document.getElementById("clothing-upload");

      if (fileInput) fileInput.value = "";

      await loadCloset();
    } catch (err) {
      setError(err.message || "Could not save clothing item.");
    } finally {
      setSaving(false);
    }
  }

  // EDIT ITEM

  function startEditing(item) {
    setEditingId(item.id);
    setEditCategory(item.category || "Unknown");
    setEditColor(item.color || "Unknown");
    setEditFabric(item.fabric || "Unknown");
    setEditPattern(item.pattern || "Unknown");

    setError("");
    setMessage("");
  }

  async function saveEdit(item) {
    setEditLoading(true);
    setError("");
    setMessage("");

    try {
      const response = await fetch(
        `${API}/clothing-items/${item.id}`,
        {
          method: "PUT",
          headers: {
            "Content-Type": "application/json"
          },
          body: JSON.stringify({
            category: editCategory,
            color: editColor,
            fabric: editFabric,
            pattern: editPattern,
            confidence: item.confidence ?? null,
            image_path: item.image_path || null
          })
        }
      );

      await readResponse(response);

      setEditingId(null);
      setMessage("Closet item updated successfully.");

      await loadCloset();
    } catch (err) {
      setError(err.message || "Could not update item.");
    } finally {
      setEditLoading(false);
    }
  }

  // DELETE ITEM

  async function deleteItem(item) {
    const confirmed = window.confirm(
      "Are you sure you want to delete this closet item?"
    );

    if (!confirmed) return;

    setError("");
    setMessage("");

    try {
      const response = await fetch(
        `${API}/clothing-items/${item.id}`,
        { method: "DELETE" }
      );

      await readResponse(response);

      setCloset(current =>
        current.filter(entry => entry.id !== item.id)
      );

      setMessage("Item deleted from your closet.");

      setRecommendation(current => {
        if (!current) return current;

        return {
          ...current,
          outfit: (current.outfit || []).filter(
            entry => entry.id !== item.id
          ),
          outfits: (current.outfits || []).map(outfit => ({
            ...outfit,
            items: (outfit.items || []).filter(
              entry => entry.id !== item.id
            )
          }))
        };
      });
    } catch (err) {
      setError(err.message || "Could not delete item.");
    }
  }

  // OUTFIT RECOMMENDATIONS

  async function getOutfitRecommendation(nextVariation = 0) {
    const finalOccasion =
      occasion === "other"
        ? customOccasion.trim()
        : occasion;

    if (!destination.trim()) {
      setRecommendationError("Please enter your destination.");
      return;
    }

    if (!finalOccasion) {
      setRecommendationError("Please select or enter an occasion.");
      return;
    }

    if (!weather || !mood || !style) {
      setRecommendationError(
        "Please select weather, mood, and personal style."
      );
      return;
    }

    if (closetLoading) {
      setRecommendationError(
        "Please wait while your Digital Closet loads."
      );
      return;
    }

    if (closetError) {
      setRecommendationError(
        "Your closet could not be loaded. Refresh your closet first."
      );
      return;
    }

    if (closet.length === 0) {
      setRecommendationError(
        "Your Digital Closet is empty. Add clothing items first."
      );
      return;
    }

    const temperatureNumber = Number(temperature);

    if (
      temperature === "" ||
      !Number.isFinite(temperatureNumber) ||
      temperatureNumber < -50 ||
      temperatureNumber > 70
    ) {
      setRecommendationError(
        "Enter a temperature between -50°C and 70°C."
      );
      return;
    }

    setRecommendationLoading(true);
    setRecommendationError("");
    setRecommendation(null);
    setVariation(nextVariation);

    try {
      const params = new URLSearchParams({
        destination: destination.trim(),
        occasion: finalOccasion,
        weather,
        temperature: String(temperatureNumber),
        mood,
        style,
        variation: String(nextVariation)
      });

      const response = await fetch(
        `${API}/recommend-outfit?${params.toString()}`
      );

      const data = await readResponse(response);

      setRecommendation(data);

      if (
        !Array.isArray(data.outfits) &&
        !Array.isArray(data.outfit)
      ) {
        setRecommendationError(
          "The recommendation API returned an unexpected response."
        );
      }
    } catch (err) {
      setRecommendationError(
        err.message || "Could not connect to the recommendation API."
      );
    } finally {
      setRecommendationLoading(false);
    }
  }

  // FILTER CLOSET

  const filteredCloset = useMemo(() => {
    const query = search.trim().toLowerCase();

    return closet.filter(item => {
      const searchableText = [
        item.category,
        item.color,
        item.fabric,
        item.pattern
      ]
        .filter(Boolean)
        .join(" ")
        .toLowerCase();

      const matchesSearch =
        !query || searchableText.includes(query);

      const matchesCategory =
        categoryFilter === "All" ||
        item.category === categoryFilter;

      const matchesColor =
        colorFilter === "All" ||
        item.color === colorFilter;

      const matchesFabric =
        fabricFilter === "All" ||
        (item.fabric || "Unknown") === fabricFilter;

      const matchesPattern =
        patternFilter === "All" ||
        (item.pattern || "Unknown") === patternFilter;

      return (
        matchesSearch &&
        matchesCategory &&
        matchesColor &&
        matchesFabric &&
        matchesPattern
      );
    });
  }, [
    closet,
    search,
    categoryFilter,
    colorFilter,
    fabricFilter,
    patternFilter
  ]);

  const recommendedOutfits = Array.isArray(recommendation?.outfits)
    ? recommendation.outfits
    : Array.isArray(recommendation?.outfit) &&
      recommendation.outfit.length > 0
      ? [{
          outfit_number: 1,
          items: recommendation.outfit
        }]
      : [];

  // USER INTERFACE

  return (
    <main className="app-container">

      <header className="app-header">
        <p className="eyebrow">YOUR PERSONAL FASHION COMPANION</p>

        <h1>My Digital Closet</h1>

        <p>
          Upload, organize, and rediscover your wardrobe with AI.
          Get outfit suggestions for wherever you are going.
        </p>
      </header>

      {error && (
        <div className="status-message error-message" role="alert">
          {error}
        </div>
      )}

      {message && (
        <div className="status-message success-message" role="status">
          {message}
        </div>
      )}

      {/* 1. ADD CLOTHING ITEM */}

      <section className="upload-section">
        <p className="eyebrow">BUILD YOUR DIGITAL WARDROBE</p>

        <h2>Add Clothing Item</h2>

        <p>
          Upload an image and let AI identify its category and colour.
          Review the result before saving it to your closet.
        </p>

        <label className="upload-label" htmlFor="clothing-upload">
          Choose Clothing Image
        </label>

        <input
          id="clothing-upload"
          type="file"
          accept="image/jpeg,image/png,image/webp"
          onChange={handleFileChange}
        />

        {preview && (
          <div className="analysis-layout">
            <div className="preview-panel">
              <img
                src={preview}
                alt="Selected clothing"
                className="preview-image"
              />

              <p className="muted-text">Selected image</p>
            </div>

            <div className="analysis-panel">
              <h3>AI Clothing Prediction</h3>

              {!analysis ? (
                <button
                  className="primary-button"
                  onClick={analyzeClothing}
                  disabled={loading}
                >
                  {loading ? "Analyzing..." : "Analyze Image"}
                </button>
              ) : (
                <>
                  <p className="muted-text">
                    Recognition source: {analysis.recognition_source || "OTD AI"}
                  </p>

                  <div className="ai-result-card">
                    <div className="ai-result-item">
                      <span>Detected Category</span>
                      <strong>{analysis.category || "Unknown"}</strong>
                      {analysis.confidence != null && (
                        <small>
                          Similarity: {Number(analysis.confidence).toFixed(2)}%
                        </small>
                      )}
                    </div>

                    <div className="ai-result-item">
                      <span>Primary Colour</span>
                      <strong>{analysis.color || "Unknown"}</strong>
                      {analysis.color_confidence != null && (
                        <small>
                          Clarity: {Number(analysis.color_confidence).toFixed(2)}%
                        </small>
                      )}
                    </div>

                    <div className="ai-result-item">
                      <span>Secondary Colour</span>
                      <strong>{analysis.secondary_color || "Not detected"}</strong>
                    </div>

                    <div className="ai-result-item">
                      <span>Material</span>
                      <strong>{analysis.attributes?.material || "Unknown"}</strong>
                      {analysis.confidence_scores?.material != null && (
                        <small>
                          Match: {Number(analysis.confidence_scores.material).toFixed(2)}%
                        </small>
                      )}
                    </div>

                    <div className="ai-result-item">
                      <span>Pattern</span>
                      <strong>{analysis.attributes?.pattern || "Unknown"}</strong>
                      {analysis.confidence_scores?.pattern != null && (
                        <small>
                          Match: {Number(analysis.confidence_scores.pattern).toFixed(2)}%
                        </small>
                      )}
                    </div>

                    <div className="ai-result-item">
                      <span>Occasion</span>
                      <strong>{analysis.attributes?.occasion || "Unknown"}</strong>
                      {analysis.confidence_scores?.occasion != null && (
                        <small>
                          Match: {Number(analysis.confidence_scores.occasion).toFixed(2)}%
                        </small>
                      )}
                    </div>

                    <div className="ai-result-item">
                      <span>Sleeve</span>
                      <strong>{analysis.attributes?.sleeve || "Unknown"}</strong>
                    </div>

                    <div className="ai-result-item">
                      <span>Neckline</span>
                      <strong>{analysis.attributes?.neckline || "Unknown"}</strong>
                    </div>
                  </div>

                  {Array.isArray(analysis.material_matches) &&
                    analysis.material_matches.length > 0 && (
                      <div className="material-matches">
                        <h4>Material Matches</h4>
                        {analysis.material_matches.map((entry, index) => (
                          <p key={`${entry.material}-${index}`}>
                            {entry.material}: {Number(entry.match_score).toFixed(2)}%
                          </p>
                        ))}
                      </div>
                    )}

                  {Array.isArray(analysis.alternatives) &&
                    analysis.alternatives.length > 0 && (
                      <div className="muted-text">
                        <strong>Other possible categories:</strong>
                        {analysis.alternatives.map((entry, index) => (
                          <p key={`${entry.category}-${index}`}>
                            {entry.category} — {entry.score}%
                          </p>
                        ))}
                      </div>
                    )}

                  <p className="muted-text">
                    AI predictions are suggestions. Please review the category and colour before saving.
                  </p>

                  <div className="form-field">
                    <label htmlFor="correct-category">Review Category</label>
                    <select
                      id="correct-category"
                      value={category}
                      onChange={e => setCategory(e.target.value)}
                    >
                      {CATEGORIES.map(value => (
                        <option key={value} value={value}>
                          {value}
                        </option>
                      ))}
                    </select>
                  </div>

                  <div className="form-field">
                    <label htmlFor="correct-color">Review Colour</label>
                    <select
                      id="correct-color"
                      value={color}
                      onChange={e => setColor(e.target.value)}
                    >
                      {COLORS.map(value => (
                        <option key={value} value={value}>
                          {value}
                        </option>
                      ))}
                    </select>
                  </div>

                  <button
                    className="primary-button"
                    onClick={saveToCloset}
                    disabled={saving}
                  >
                    {saving ? "Saving..." : "Save to My Closet"}
                  </button>
                </>
              )}
            </div>
          </div>
        )}
      </section>

      {/* 2. PERSONAL STYLE PROFILE */}

      <section
        className="profile-compact"
        style={{
          margin: "24px 0",
          padding: "18px 22px",
          borderRadius: "16px",
          background: "#fff",
          border: "1px solid #eadfe7",
          boxShadow: "0 4px 16px rgba(0,0,0,0.04)"
        }}
      >
        <div
          onClick={() => setProfileOpen(!profileOpen)}
          role="button"
          tabIndex={0}
          onKeyDown={e => {
            if (e.key === "Enter" || e.key === " ") {
              setProfileOpen(!profileOpen);
            }
          }}
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            gap: "12px",
            cursor: "pointer"
          }}
        >
          <div>
            <p className="eyebrow" style={{ marginBottom: "4px" }}>
              MAKE OTD PERSONAL
            </p>

            <h2 style={{ margin: 0, fontSize: "20px" }}>
              My Profile ✨
            </h2>

            <p
              className="muted-text"
              style={{ margin: "5px 0 0", fontSize: "13px" }}
            >
              Style: {profile.preferredStyle} · Comfort:{" "}
              {profile.comfortPreference}
            </p>
          </div>

          <button
            type="button"
            className="secondary-button"
            onClick={e => {
              e.stopPropagation();
              setProfileOpen(!profileOpen);
            }}
            style={{ whiteSpace: "nowrap" }}
          >
            {profileOpen ? "Close ▲" : "Edit Profile ▼"}
          </button>
        </div>

        {profileOpen && (
          <div
            style={{
              marginTop: "18px",
              paddingTop: "16px",
              borderTop: "1px solid rgba(22, 12, 12, 0.07)",
              display: "grid",
              gridTemplateColumns: "repeat(auto-fit, minmax(190px, 1fr))",
              gap: "14px"
            }}
          >
            <div className="form-field">
              <label htmlFor="profile-style">
                Preferred Fashion Style
              </label>

              <select
                id="profile-style"
                value={profile.preferredStyle}
                onChange={e =>
                  updateProfile("preferredStyle", e.target.value)
                }
              >
                {STYLES.map(value => (
                  <option key={value} value={value}>
                    {value.replace(/\b\w/g, letter =>
                      letter.toUpperCase()
                    )}
                  </option>
                ))}
              </select>
            </div>

            <div className="form-field">
              <label htmlFor="body-shape">
                Body Shape (Optional)
              </label>

              <select
                id="body-shape"
                value={profile.bodyShape}
                onChange={e =>
                  updateProfile("bodyShape", e.target.value)
                }
              >
                <option value="Not specified">Prefer not to specify</option>
                <option value="Hourglass">Hourglass</option>
                <option value="Pear">Pear</option>
                <option value="Apple">Apple</option>
                <option value="Rectangle">Rectangle</option>
                <option value="Inverted Triangle">Inverted Triangle</option>
              </select>
            </div>

            <div className="form-field">
              <label htmlFor="favorite-colors">
                Favourite Colours
              </label>

              <select
                id="favorite-colors"
                multiple
                value={profile.favoriteColors}
                onChange={e =>
                  updateProfile(
                    "favoriteColors",
                    Array.from(
                      e.target.selectedOptions,
                      option => option.value
                    )
                  )
                }
              >
                {COLORS.filter(value => value !== "Unknown").map(value => (
                  <option key={value} value={value}>
                    {value}
                  </option>
                ))}
              </select>

              <small>Hold Ctrl to select multiple colours.</small>
            </div>

            <div className="form-field">
              <label htmlFor="preferred-categories">
                Preferred Clothing Categories
              </label>

              <select
                id="preferred-categories"
                multiple
                value={profile.preferredCategories}
                onChange={e =>
                  updateProfile(
                    "preferredCategories",
                    Array.from(
                      e.target.selectedOptions,
                      option => option.value
                    )
                  )
                }
              >
                {CATEGORIES.filter(value => value !== "Unknown").map(value => (
                  <option key={value} value={value}>
                    {value}
                  </option>
                ))}
              </select>

              <small>Hold Ctrl to select multiple categories.</small>
            </div>

            <div className="form-field">
              <label htmlFor="comfort-preference">
                Comfort Preference
              </label>

              <select
                id="comfort-preference"
                value={profile.comfortPreference}
                onChange={e =>
                  updateProfile("comfortPreference", e.target.value)
                }
              >
                <option value="Comfortable">Comfortable</option>
                <option value="Relaxed Fit">Relaxed Fit</option>
                <option value="Fitted">Fitted</option>
                <option value="Oversized">Oversized</option>
                <option value="Elegant">Elegant</option>
              </select>
            </div>

            <div
              style={{
                display: "flex",
                alignItems: "end"
              }}
            >
              <button
                className="primary-button"
                onClick={saveProfile}
                style={{ width: "100%" }}
              >
                Save My Profile
              </button>
            </div>
          </div>
        )}
      </section>

      {/* 3. OUTFIT RECOMMENDATIONS */}

      <section className="recommendation-section">
        <div className="section-heading">
          <div>
            <p className="eyebrow">STYLE IT WITH AI</p>

            <h2>Outfit Recommendations</h2>

            <p>
              Tell OTD about your plans. It will create outfit
              combinations using clothes saved in your Digital Closet.
            </p>
          </div>
        </div>

        <div className="recommendation-form">
          <div className="form-field">
            <label htmlFor="destination">
              1. Where are you going?
            </label>

            <input
              id="destination"
              type="text"
              list="destination-suggestions"
              value={destination}
              onChange={e => setDestination(e.target.value)}
              placeholder="Example: Beach, College, Restaurant..."
            />

            <datalist id="destination-suggestions">
              {DESTINATIONS.map(place => (
                <option key={place} value={place} />
              ))}
            </datalist>

            <small>Choose a suggestion or type any destination.</small>
          </div>

          <div className="preference-grid">
            <div className="form-field">
              <label htmlFor="occasion">
                2. What is the occasion?
              </label>

              <select
                id="occasion"
                value={occasion}
                onChange={e => setOccasion(e.target.value)}
              >
                <option value="">Select an occasion</option>

                {OCCASIONS.map(value => (
                  <option key={value} value={value}>
                    {value.replace(/\b\w/g, letter =>
                      letter.toUpperCase()
                    )}
                  </option>
                ))}

                <option value="other">Other / Custom Occasion</option>
              </select>
            </div>

            {occasion === "other" && (
              <div className="form-field">
                <label htmlFor="custom-occasion">
                  Enter Your Occasion
                </label>

                <input
                  id="custom-occasion"
                  type="text"
                  value={customOccasion}
                  onChange={e => setCustomOccasion(e.target.value)}
                  placeholder="Example: Farewell, graduation..."
                />
              </div>
            )}

            <div className="form-field">
              <label htmlFor="weather">3. What is the weather?</label>

              <select
                id="weather"
                value={weather}
                onChange={e => setWeather(e.target.value)}
              >
                {WEATHER_OPTIONS.map(value => (
                  <option key={value} value={value}>
                    {value.charAt(0).toUpperCase() + value.slice(1)}
                  </option>
                ))}
              </select>
            </div>

            <div className="form-field">
              <label htmlFor="temperature">4. Temperature (°C)</label>

              <input
                id="temperature"
                type="number"
                min="-50"
                max="70"
                value={temperature}
                onChange={e => setTemperature(e.target.value)}
                placeholder="Example: 28"
              />
            </div>

            <div className="form-field">
              <label htmlFor="mood">5. How do you want to feel?</label>

              <select
                id="mood"
                value={mood}
                onChange={e => setMood(e.target.value)}
              >
                {MOODS.map(value => (
                  <option key={value} value={value}>
                    {value.charAt(0).toUpperCase() + value.slice(1)}
                  </option>
                ))}
              </select>
            </div>

            <div className="form-field">
              <label htmlFor="style">6. Choose your personal style</label>

              <select
                id="style"
                value={style}
                onChange={e => setStyle(e.target.value)}
              >
                {STYLES.map(value => (
                  <option key={value} value={value}>
                    {value.replace(/\b\w/g, letter =>
                      letter.toUpperCase()
                    )}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <button
            className="primary-button generate-button"
            onClick={() => getOutfitRecommendation(0)}
            disabled={recommendationLoading}
          >
            {recommendationLoading
              ? "Creating Your Outfit..."
              : "✨ Generate My Outfit"}
          </button>

          <p className="recommendation-hint">
            Recommendations are based on your saved clothes,
            occasion, destination, weather, mood, and style.
          </p>
        </div>

        {recommendationError && (
          <div className="status-message error-message" role="alert">
            {recommendationError}
          </div>
        )}

        {recommendationLoading && (
          <p className="muted-text loading-text">
            Looking through your Digital Closet and creating outfit ideas...
          </p>
        )}

        {recommendation && !recommendationLoading && (
          <div className="recommendation-result">
            <h3>
              Your Outfit for {recommendation.destination || destination}
            </h3>

            <p className="recommendation-details">
              Occasion: {recommendation.occasion || occasion}
              {" | "}
              Weather: {recommendation.weather || weather}
              {" | "}
              Temperature: {recommendation.temperature ?? temperature}°C
              {" | "}
              Mood: {recommendation.mood || mood}
              {" | "}
              Style: {recommendation.style || style}
            </p>

            {recommendation.message && (
              <p className="recommendation-message">
                {recommendation.message}
              </p>
            )}

            {recommendedOutfits.length > 0 ? (
              <>
                {recommendedOutfits.map((outfit, outfitIndex) => (
                  <div
                    className="outfit-option"
                    key={outfit.outfit_number || outfitIndex}
                  >
                    <div className="outfit-heading">
                      <h3>
                        Outfit {outfit.outfit_number || outfitIndex + 1}
                      </h3>

                      {outfit.match_score != null && (
                        <span className="match-score">
                          {outfit.match_score}% Match
                        </span>
                      )}
                    </div>

                    <div className="recommendation-grid">
                      {(outfit.items || []).map((item, index) => (
                        <article
                          className="recommendation-card"
                          key={item.id ?? `${item.category}-${index}`}
                        >
                          {item.image_path ? (
                            <img
                              src={getImageUrl(item.image_path)}
                              alt={`${item.color || ""} ${item.category || "Clothing item"}`}
                              className="recommendation-image"
                              onError={e => {
                                e.currentTarget.style.display = "none";
                              }}
                            />
                          ) : (
                            <div className="image-placeholder">
                              No image available
                            </div>
                          )}

                          <div className="recommendation-card-content">
                            <h4>{item.category || "Clothing item"}</h4>
                            <p>Color: {item.color || "Unknown"}</p>

                            {item.fabric && <p>Fabric: {item.fabric}</p>}
                            {item.pattern && <p>Pattern: {item.pattern}</p>}
                          </div>
                        </article>
                      ))}
                    </div>
                  </div>
                ))}

                <button
                  className="generate-another-btn"
                  onClick={() =>
                    getOutfitRecommendation(variation + 1)
                  }
                  disabled={recommendationLoading}
                >
                  Generate Another Outfit
                </button>
              </>
            ) : (
              <div className="empty-closet">
                <h3>No complete outfit combinations found</h3>

                <p>
                  Add a dress or add both a top and a bottom to your
                  Digital Closet. OTD cannot recommend clothes that
                  are not saved in your wardrobe.
                </p>
              </div>
            )}
          </div>
        )}
      </section>

      {/* 4. DIGITAL CLOSET */}

      <section className="closet-section">
        <div className="section-heading">
          <div>
            <h2>My Wardrobe</h2>

            <p>
              {closet.length} saved item
              {closet.length !== 1 ? "s" : ""}
            </p>
          </div>

          <button
            className="secondary-button"
            onClick={loadCloset}
            disabled={closetLoading}
          >
            {closetLoading ? "Refreshing..." : "Refresh Closet"}
          </button>
        </div>

        <div className="closet-controls">
          <input
            type="search"
            placeholder="Search category, colour, fabric..."
            value={search}
            onChange={e => setSearch(e.target.value)}
            aria-label="Search closet"
          />

          <select
            value={categoryFilter}
            onChange={e => setCategoryFilter(e.target.value)}
            aria-label="Filter by category"
          >
            <option value="All">All categories</option>

            {CATEGORIES.map(value => (
              <option key={value} value={value}>
                {value}
              </option>
            ))}
          </select>

          <select
            value={colorFilter}
            onChange={e => setColorFilter(e.target.value)}
            aria-label="Filter by colour"
          >
            <option value="All">All colours</option>

            {COLORS.map(value => (
              <option key={value} value={value}>
                {value}
              </option>
            ))}
          </select>

          <select
            value={fabricFilter}
            onChange={e => setFabricFilter(e.target.value)}
            aria-label="Filter by fabric"
          >
            <option value="All">All fabrics</option>

            {FABRICS.map(value => (
              <option key={value} value={value}>
                {value}
              </option>
            ))}
          </select>

          <select
            value={patternFilter}
            onChange={e => setPatternFilter(e.target.value)}
            aria-label="Filter by pattern"
          >
            <option value="All">All patterns</option>

            {PATTERNS.map(value => (
              <option key={value} value={value}>
                {value}
              </option>
            ))}
          </select>
        </div>

        {closetLoading ? (
          <div className="empty-closet">
            <h3>Loading your wardrobe...</h3>
          </div>
        ) : closetError ? (
          <div className="empty-closet">
            <h3>Could not load your wardrobe</h3>
            <p>{closetError}</p>

            <button
              className="primary-button"
              onClick={loadCloset}
            >
              Try Again
            </button>
          </div>
        ) : filteredCloset.length === 0 ? (
          <div className="empty-closet">
            <h3>
              {closet.length === 0
                ? "Your closet is empty"
                : "No matching items"}
            </h3>

            <p>
              {closet.length === 0
                ? "Analyze and save your first clothing image above."
                : "Try a different search or change your filters."}
            </p>
          </div>
        ) : (
          <div className="closet-grid">
            {filteredCloset.map(item => (
              <article className="closet-card" key={item.id}>
                {item.image_path ? (
                  <img
                    src={getImageUrl(item.image_path)}
                    alt={`${item.color || ""} ${item.category || "Clothing"}`}
                    className="closet-image"
                    onError={e => {
                      e.currentTarget.style.display = "none";
                    }}
                  />
                ) : (
                  <div className="image-placeholder">
                    No image available
                  </div>
                )}

                <div className="closet-card-content">
                  {editingId === item.id ? (
                    <>
                      <div className="form-field">
                        <label>Category</label>

                        <select
                          value={editCategory}
                          onChange={e => setEditCategory(e.target.value)}
                        >
                          {CATEGORIES.map(value => (
                            <option key={value} value={value}>
                              {value}
                            </option>
                          ))}
                        </select>
                      </div>

                      <div className="form-field">
                        <label>Colour</label>

                        <select
                          value={editColor}
                          onChange={e => setEditColor(e.target.value)}
                        >
                          {COLORS.map(value => (
                            <option key={value} value={value}>
                              {value}
                            </option>
                          ))}
                        </select>
                      </div>

                      <div className="form-field">
                        <label>Fabric</label>

                        <select
                          value={editFabric}
                          onChange={e => setEditFabric(e.target.value)}
                        >
                          {FABRICS.map(value => (
                            <option key={value} value={value}>
                              {value}
                            </option>
                          ))}
                        </select>
                      </div>

                      <div className="form-field">
                        <label>Pattern</label>

                        <select
                          value={editPattern}
                          onChange={e => setEditPattern(e.target.value)}
                        >
                          {PATTERNS.map(value => (
                            <option key={value} value={value}>
                              {value}
                            </option>
                          ))}
                        </select>
                      </div>

                      <div className="button-row">
                        <button
                          className="primary-button"
                          onClick={() => saveEdit(item)}
                          disabled={editLoading}
                        >
                          {editLoading ? "Saving..." : "Save Changes"}
                        </button>

                        <button
                          className="secondary-button"
                          onClick={() => setEditingId(null)}
                          disabled={editLoading}
                        >
                          Cancel
                        </button>
                      </div>
                    </>
                  ) : (
                    <>
                      <h3>{item.category || "Uncategorized"}</h3>

                      <p>Colour: {item.color || "Unknown"}</p>

                      {item.fabric && <p>Fabric: {item.fabric}</p>}
                      {item.pattern && <p>Pattern: {item.pattern}</p>}

                      {item.confidence != null && (
                        <p className="muted-text">
                          Category similarity score:{" "}
                          {Number(item.confidence).toFixed(2)}%
                        </p>
                      )}

                      <div className="button-row">
                        <button
                          className="secondary-button"
                          onClick={() => startEditing(item)}
                        >
                          Edit
                        </button>

                        <button
                          className="delete-button"
                          onClick={() => deleteItem(item)}
                        >
                          Delete
                        </button>
                      </div>
                    </>
                  )}
                </div>
              </article>
            ))}
          </div>
        )}
      </section>

    </main>
  );
}

export default App;
