# ai/image-detection/postprocessing/knowledge_base.py

"""
Agronomic Knowledge Base: Static pathology metadata for detected crop diseases.

This module provides a read-only knowledge base mapping YOLO model class labels
to structured pathology metadata including taxonomy, pathogen information,
host crops, and baseline agronomic guidance.

This module is stateless and contains ONLY pathology facts.
It does NOT:
- Run YOLO inference
- Calculate severity or coverage
- Provide chemical dosages or spray schedules
- Provide biological treatment specifics
- Access databases or PostGIS
- Generate farmer advisories

Treatment strategies belong to:
- advisory/disease_advisory_map.py (chemical controls)
- advisory/bio_fungicide_guidance.py (biological controls)
- advisory/advisory_builder.py (multilingual advisory composition)
"""

from typing import Dict, Any, List

# Priority diseases for surveillance escalation
PRIORITY_DISEASES = {
    "late_blight",
    "early_blight",
    "rice_blast",
    "bacterial_leaf_blight",
    "sheath_blight",
    "sigatoka_leaf_spot",
    "quick_wilt",
}


class UnknownDiseaseClassError(Exception):
    """Raised when a YOLO class label is not found in the knowledge base."""

    def __init__(self, class_label: str):
        self.class_label = class_label
        super().__init__(
            f"Unknown disease class: '{class_label}'. "
            f"This class exists in the YOLO model but has no corresponding "
            f"pathology metadata in the knowledge base."
        )


# ---------------------------------------------------------------------------
# Disease Knowledge Base
# ---------------------------------------------------------------------------
# Static mapping of YOLO model class labels to pathology metadata.
#
# IMPORTANT: Values marked with # TODO: verify against authoritative pathology source
# are placeholders and must be validated against peer-reviewed plant pathology
# references (e.g., Agrios "Plant Pathology", APS Compendiums) before production use.
# ---------------------------------------------------------------------------

DISEASE_KNOWLEDGE_BASE: Dict[str, Dict[str, Any]] = {
    "late_blight": {
        "class_label": "late_blight",
        "disease_name": "Late blight",
        "taxonomy": {
            "kingdom": "Chromista",  # TODO: verify against authoritative pathology source
            "phylum": "Oomycota",  # TODO: verify against authoritative pathology source
            "class": "Oomycetes",  # TODO: verify against authoritative pathology source
            "order": "Peronosporales",  # TODO: verify against authoritative pathology source
            "family": "Peronosporaceae",  # TODO: verify against authoritative pathology source
            "genus": "Phytophthora",  # TODO: verify against authoritative pathology source
            "species": "infestans",  # TODO: verify against authoritative pathology source
        },
        "pathogen": {
            "type": "oomycete",  # TODO: verify against authoritative pathology source
            "scientific_name": "Phytophthora infestans",  # TODO: verify against authoritative pathology source
            "common_description": "Water mold causing rapid necrosis of leaves, stems, and tubers",  # TODO: verify against authoritative pathology source
        },
        "host_crops": [
            "potato",  # TODO: verify against authoritative pathology source
            "tomato",  # TODO: verify against authoritative pathology source
        ],
        "baseline_guidance": {
            "symptom_summary": "Dark water-soaked lesions on leaves with white fungal growth on undersides during humid conditions; rapid progression to black necrotic tissue",  # TODO: verify against authoritative pathology source
            "favorable_conditions": [
                "Cool temperatures (15-25°C)",  # TODO: verify against authoritative pathology source
                "High humidity (>90%)",  # TODO: verify against authoritative pathology source
                "Prolonged leaf wetness",  # TODO: verify against authoritative pathology source
            ],
            "monitoring_notes": [
                "Inspect lower canopy first",  # TODO: verify against authoritative pathology source
                "Check during cool, wet weather",  # TODO: verify against authoritative pathology source
                "Monitor field edges and low-lying areas",  # TODO: verify against authoritative pathology source
            ],
            "general_ipm_principles": [
                "Use certified disease-free seed potatoes",  # TODO: verify against authoritative pathology source
                "Remove and destroy infected plant debris",  # TODO: verify against authoritative pathology source
                "Ensure adequate plant spacing for air circulation",  # TODO: verify against authoritative pathology source
                "Avoid overhead irrigation",  # TODO: verify against authoritative pathology source
            ],
        },
    },
    "early_blight": {
        "class_label": "early_blight",
        "disease_name": "Early blight",
        "taxonomy": {
            "kingdom": "Fungi",  # TODO: verify against authoritative pathology source
            "phylum": "Ascomycota",  # TODO: verify against authoritative pathology source
            "class": "Dothideomycetes",  # TODO: verify against authoritative pathology source
            "order": "Pleosporales",  # TODO: verify against authoritative pathology source
            "family": "Pleosporaceae",  # TODO: verify against authoritative pathology source
            "genus": "Alternaria",  # TODO: verify against authoritative pathology source
            "species": "solani",  # TODO: verify against authoritative pathology source
        },
        "pathogen": {
            "type": "fungus",  # TODO: verify against authoritative pathology source
            "scientific_name": "Alternaria solani",  # TODO: verify against authoritative pathology source
            "common_description": "True fungus causing concentric ring lesions primarily on older foliage",  # TODO: verify against authoritative pathology source
        },
        "host_crops": [
            "tomato",  # TODO: verify against authoritative pathology source
            "potato",  # TODO: verify against authoritative pathology source
        ],
        "baseline_guidance": {
            "symptom_summary": "Dark brown to black spots with characteristic concentric target-board pattern; primarily affects older lower leaves first",  # TODO: verify against authoritative pathology source
            "favorable_conditions": [
                "Warm temperatures (24-29°C)",  # TODO: verify against authoritative pathology source
                "Alternating wet and dry conditions",  # TODO: verify against authoritative pathology source
                "Nutrient stress or plant weakness",  # TODO: verify against authoritative pathology source
            ],
            "monitoring_notes": [
                "Begin scouting at early flowering",  # TODO: verify against authoritative pathology source
                "Focus on lower canopy and older leaves",  # TODO: verify against authoritative pathology source
                "Monitor during warm, humid periods",  # TODO: verify against authoritative pathology source
            ],
            "general_ipm_principles": [
                "Practice crop rotation with non-solanaceous crops",  # TODO: verify against authoritative pathology source
                "Remove and destroy infected plant debris",  # TODO: verify against authoritative pathology source
                "Maintain adequate plant nutrition",  # TODO: verify against authoritative pathology source
                "Use drip irrigation to keep foliage dry",  # TODO: verify against authoritative pathology source
            ],
        },
    },
    "bacterial_spot": {
        "class_label": "bacterial_spot",
        "disease_name": "Bacterial spot",
        "taxonomy": {
            "kingdom": "Bacteria",  # TODO: verify against authoritative pathology source
            "phylum": "Proteobacteria",  # TODO: verify against authoritative pathology source
            "class": "Gammaproteobacteria",  # TODO: verify against authoritative pathology source
            "order": "Xanthomonadales",  # TODO: verify against authoritative pathology source
            "family": "Xanthomonadaceae",  # TODO: verify against authoritative pathology source
            "genus": "Xanthomonas",  # TODO: verify against authoritative pathology source
            "species": "euvesicatoria",  # TODO: verify against authoritative pathology source
        },
        "pathogen": {
            "type": "bacterium",  # TODO: verify against authoritative pathology source
            "scientific_name": "Xanthomonas spp.",  # TODO: verify against authoritative pathology source
            "common_description": "Bacterial pathogen causing small angular water-soaked spots that become scabby",  # TODO: verify against authoritative pathology source
        },
        "host_crops": [
            "tomato",  # TODO: verify against authoritative pathology source
            "pepper",  # TODO: verify against authoritative pathology source
        ],
        "baseline_guidance": {
            "symptom_summary": "Small dark water-soaked angular spots on leaves; raised scabby spots on fruit; lesions often surrounded by yellow halo",  # TODO: verify against authoritative pathology source
            "favorable_conditions": [
                "Warm temperatures (25-30°C)",  # TODO: verify against authoritative pathology source
                "High humidity and rainfall",  # TODO: verify against authoritative pathology source
                "Windy conditions spreading bacteria",  # TODO: verify against authoritative pathology source
            ],
            "monitoring_notes": [
                "Inspect after rain events",  # TODO: verify against authoritative pathology source
                "Check lower leaves and fruit",  # TODO: verify against authoritative pathology source
                "Monitor during warm, wet weather",  # TODO: verify against authoritative pathology source
            ],
            "general_ipm_principles": [
                "Use certified disease-free seeds and transplants",  # TODO: verify against authoritative pathology source
                "Avoid working in fields when plants are wet",  # TODO: verify against authoritative pathology source
                "Practice crop rotation",  # TODO: verify against authoritative pathology source
                "Remove and destroy infected plant material",  # TODO: verify against authoritative pathology source
            ],
        },
    },
    "leaf_mold": {
        "class_label": "leaf_mold",
        "disease_name": "Leaf mold",
        "taxonomy": {
            "kingdom": "Fungi",  # TODO: verify against authoritative pathology source
            "phylum": "Ascomycota",  # TODO: verify against authoritative pathology source
            "class": "Dothideomycetes",  # TODO: verify against authoritative pathology source
            "order": "Pleosporales",  # TODO: verify against authoritative pathology source
            "family": "Mycovellosiellaceae",  # TODO: verify against authoritative pathology source
            "genus": "Passalora",  # TODO: verify against authoritative pathology source
            "species": "fulva",  # TODO: verify against authoritative pathology source
        },
        "pathogen": {
            "type": "fungus",  # TODO: verify against authoritative pathology source
            "scientific_name": "Passalora fulva (syn. Cladosporium fulvum)",  # TODO: verify against authoritative pathology source
            "common_description": "Fungal pathogen causing yellow leaf spots with olive-green mold on undersides",  # TODO: verify against authoritative pathology source
        },
        "host_crops": [
            "tomato",  # TODO: verify against authoritative pathology source
        ],
        "baseline_guidance": {
            "symptom_summary": "Pale green to yellowish spots on upper leaf surfaces; dense olive-green to grayish-brown fuzzy mold on corresponding lower leaf surfaces",  # TODO: verify against authoritative pathology source
            "favorable_conditions": [
                "High humidity (>85%)",  # TODO: verify against authoritative pathology source
                "Moderate temperatures (22-24°C)",  # TODO: verify against authoritative pathology source
                "Poor air circulation",  # TODO: verify against authoritative pathology source
                "Greenhouse or high tunnel conditions",  # TODO: verify against authoritative pathology source
            ],
            "monitoring_notes": [
                "Check undersides of lower leaves",  # TODO: verify against authoritative pathology source
                "Monitor during humid conditions",  # TODO: verify against authoritative pathology source
                "Inspect greenhouse plantings closely",  # TODO: verify against authoritative pathology source
            ],
            "general_ipm_principles": [
                "Improve air circulation and reduce humidity",  # TODO: verify against authoritative pathology source
                "Avoid overhead irrigation",  # TODO: verify against authoritative pathology source
                "Remove and destroy infected leaves",  # TODO: verify against authoritative pathology source
                "Use resistant varieties when available",  # TODO: verify against authoritative pathology source
            ],
        },
    },
    "septoria_leaf_spot": {
        "class_label": "septoria_leaf_spot",
        "disease_name": "Septoria leaf spot",
        "taxonomy": {
            "kingdom": "Fungi",  # TODO: verify against authoritative pathology source
            "phylum": "Ascomycota",  # TODO: verify against authoritative pathology source
            "class": "Dothideomycetes",  # TODO: verify against authoritative pathology source
            "order": "Pleosporales",  # TODO: verify against authoritative pathology source
            "family": "Mycosphaerellaceae",  # TODO: verify against authoritative pathology source
            "genus": "Septoria",  # TODO: verify against authoritative pathology source
            "species": "lycopersici",  # TODO: verify against authoritative pathology source
        },
        "pathogen": {
            "type": "fungus",  # TODO: verify against authoritative pathology source
            "scientific_name": "Septoria lycopersici",  # TODO: verify against authoritative pathology source
            "common_description": "Fungal pathogen causing small circular spots with dark margins and tan centers containing tiny fruiting bodies",  # TODO: verify against authoritative pathology source
        },
        "host_crops": [
            "tomato",  # TODO: verify against authoritative pathology source
        ],
        "baseline_guidance": {
            "symptom_summary": "Small circular spots (1.5-3mm) with dark brown margins and tan to gray centers; tiny black pycnidia visible in spot centers with magnification",  # TODO: verify against authoritative pathology source
            "favorable_conditions": [
                "Warm temperatures (20-25°C)",  # TODO: verify against authoritative pathology source
                "Wet or humid conditions",  # TODO: verify against authoritative pathology source
                "Splashing water dispersing spores",  # TODO: verify against authoritative pathology source
            ],
            "monitoring_notes": [
                "Begin scouting at transplanting",  # TODO: verify against authoritative pathology source
                "Check lower leaves first",  # TODO: verify against authoritative pathology source
                "Monitor after rain events",  # TODO: verify against authoritative pathology source
            ],
            "general_ipm_principles": [
                "Practice 3-year crop rotation",  # TODO: verify against authoritative pathology source
                "Remove infected lower leaves",  # TODO: verify against authoritative pathology source
                "Mulch around plants to prevent soil splash",  # TODO: verify against authoritative pathology source
                "Use drip irrigation",  # TODO: verify against authoritative pathology source
            ],
        },
    },
    "target_spot": {
        "class_label": "target_spot",
        "disease_name": "Target spot",
        "taxonomy": {
            "kingdom": "Fungi",  # TODO: verify against authoritative pathology source
            "phylum": "Ascomycota",  # TODO: verify against authoritative pathology source
            "class": "Dothideomycetes",  # TODO: verify against authoritative pathology source
            "order": "Pleosporales",  # TODO: verify against authoritative pathology source
            "family": "Corynesporascaceae",  # TODO: verify against authoritative pathology source
            "genus": "Corynespora",  # TODO: verify against authoritative pathology source
            "species": "cassiicola",  # TODO: verify against authoritative pathology source
        },
        "pathogen": {
            "type": "fungus",  # TODO: verify against authoritative pathology source
            "scientific_name": "Corynespora cassiicola",  # TODO: verify against authoritative pathology source
            "common_description": "Fungal pathogen causing large brown lesions with concentric rings and target-like appearance",  # TODO: verify against authoritative pathology source
        },
        "host_crops": [
            "tomato",  # TODO: verify against authoritative pathology source
            "cucumber",  # TODO: verify against authoritative pathology source
            "papaya",  # TODO: verify against authoritative pathology source
        ],
        "baseline_guidance": {
            "symptom_summary": "Large brown lesions with concentric rings giving target-board appearance; lesions may have yellow halo; can affect leaves, stems, and fruit",  # TODO: verify against authoritative pathology source
            "favorable_conditions": [
                "Warm temperatures",  # TODO: verify against authoritative pathology source
                "High humidity",  # TODO: verify against authoritative pathology source
                "Dense canopy conditions",  # TODO: verify against authoritative pathology source
            ],
            "monitoring_notes": [
                "Inspect middle and lower canopy",  # TODO: verify against authoritative pathology source
                "Monitor during warm, humid periods",  # TODO: verify against authoritative pathology source
                "Check fruit for sunken lesions",  # TODO: verify against authoritative pathology source
            ],
            "general_ipm_principles": [
                "Improve air circulation through pruning",  # TODO: verify against authoritative pathology source
                "Remove infected plant debris",  # TODO: verify against authoritative pathology source
                "Avoid overhead irrigation",  # TODO: verify against authoritative pathology source
                "Practice crop rotation",  # TODO: verify against authoritative pathology source
            ],
        },
    },
    "mosaic_virus": {
        "class_label": "mosaic_virus",
        "disease_name": "Mosaic virus",
        "taxonomy": {
            "kingdom": "Viruses",
            "family": "Virgaviridae",
            "genus": "Tobamovirus",
            "species": "Tobacco mosaic virus",
        },
        "pathogen": {
            "type": "virus",
            "scientific_name": "Tobacco mosaic virus (TMV) or related",
            "common_description": "Viral pathogen causing mosaic patterning, leaf distortion, and stunted growth",
        },
        "host_crops": ["tomato", "pepper", "tobacco"],
        "baseline_guidance": {
            "symptom_summary": "Mosaic pattern of light and dark green on leaves; leaf distortion; stunted growth",
            "favorable_conditions": ["Mechanical transmission during handling", "Contaminated tools"],
            "monitoring_notes": ["Inspect young foliage for distortion"],
            "general_ipm_principles": ["Use virus-resistant varieties", "Disinfect tools between plants"],
        },
    },
    "cercospora_leaf_spot": {
        "class_label": "cercospora_leaf_spot",
        "disease_name": "Cercospora Leaf Spot / Gray Leaf Spot",
        "taxonomy": {
            "kingdom": "Fungi",
            "phylum": "Ascomycota",
            "class": "Dothideomycetes",
            "order": "Mycosphaerellales",
            "family": "Mycosphaerellaceae",
            "genus": "Cercospora",
            "species": "zeae-maydis",
        },
        "pathogen": {
            "type": "fungus",
            "scientific_name": "Cercospora zeae-maydis",
            "common_description": "Fungal pathogen causing rectangular necrotic leaf lesions delimited by leaf veins.",
        },
        "host_crops": ["corn", "maize"],
        "baseline_guidance": {
            "symptom_summary": "Small tan to brown rectangular lesions parallel to leaf veins, coalescing under humid conditions.",
            "favorable_conditions": ["Warm temperatures (25-32°C)", "High relative humidity (>90%)", "Extended dew periods"],
            "monitoring_notes": ["Scout lower canopy first around flowering", "Check fields with previous corn residue"],
            "general_ipm_principles": ["Crop rotation", "Resistant hybrid selection", "Foliar fungicide application if economic threshold reached"],
        },
    },
    "common_rust": {
        "class_label": "common_rust",
        "disease_name": "Common Rust",
        "taxonomy": {
            "kingdom": "Fungi",
            "phylum": "Basidiomycota",
            "class": "Pucciniomycetes",
            "order": "Pucciniales",
            "family": "Pucciniaceae",
            "genus": "Puccinia",
            "species": "sorghi",
        },
        "pathogen": {
            "type": "fungus",
            "scientific_name": "Puccinia sorghi",
            "common_description": "Obligate biotrophic rust fungus causing reddish-brown pustules on both leaf surfaces.",
        },
        "host_crops": ["corn", "maize"],
        "baseline_guidance": {
            "symptom_summary": "Circular to elongate golden-brown to cinnamon-brown pustules on upper and lower leaf surfaces.",
            "favorable_conditions": ["Moderate temperatures (16-25°C)", "High humidity", "Cool nights with heavy dew"],
            "monitoring_notes": ["Inspect upper leaves during vegetative and reproductive stages"],
            "general_ipm_principles": ["Plant resistant corn hybrids", "Early planting to escape spore showers"],
        },
    },
    "northern_leaf_blight": {
        "class_label": "northern_leaf_blight",
        "disease_name": "Northern Leaf Blight",
        "taxonomy": {
            "kingdom": "Fungi",
            "phylum": "Ascomycota",
            "class": "Dothideomycetes",
            "order": "Pleosporales",
            "family": "Pleosporaceae",
            "genus": "Exserohilum",
            "species": "turcicum",
        },
        "pathogen": {
            "type": "fungus",
            "scientific_name": "Exserohilum turcicum",
            "common_description": "Fungal pathogen causing long, elliptical grayish-green cigar-shaped lesions.",
        },
        "host_crops": ["corn", "maize", "sorghum"],
        "baseline_guidance": {
            "symptom_summary": "Long, elliptical grayish-green cigar-shaped lesions on leaves that turn tan to brown.",
            "favorable_conditions": ["Moderate temperatures (18-27°C)", "Extended wet periods (6-18 hours)"],
            "monitoring_notes": ["Inspect lower leaves before silking"],
            "general_ipm_principles": ["Resistant hybrids", "Crop residue management", "Fungicides under high disease pressure"],
        },
    },
    "apple_scab": {
        "class_label": "apple_scab",
        "disease_name": "Apple Scab",
        "taxonomy": {
            "kingdom": "Fungi",
            "phylum": "Ascomycota",
            "class": "Dothideomycetes",
            "order": "Venturiales",
            "family": "Venturiaceae",
            "genus": "Venturia",
            "species": "inaequalis",
        },
        "pathogen": {
            "type": "fungus",
            "scientific_name": "Venturia inaequalis",
            "common_description": "Fungal disease causing olive-green to black velvety spots on leaves and fruit.",
        },
        "host_crops": ["apple"],
        "baseline_guidance": {
            "symptom_summary": "Olive-green to dark brown circular spots on leaves and fruit.",
            "favorable_conditions": ["Cool, wet spring weather", "Prolonged leaf wetness"],
            "monitoring_notes": ["Scout new vegetative growth in early spring"],
            "general_ipm_principles": ["Leaf litter sanitation", "Preventative fungicide sprays during bud break"],
        },
    },
    "black_rot": {
        "class_label": "black_rot",
        "disease_name": "Black Rot",
        "taxonomy": {
            "kingdom": "Fungi",
            "phylum": "Ascomycota",
            "class": "Dothideomycetes",
            "order": "Botryosphaeriales",
            "family": "Botryosphaeriaceae",
            "genus": "Botryosphaeria",
            "species": "obtusa",
        },
        "pathogen": {
            "type": "fungus",
            "scientific_name": "Botryosphaeria obtusa",
            "common_description": "Fungal pathogen causing leaf spots (frog-eye), cankers, and fruit rot.",
        },
        "host_crops": ["apple", "grape"],
        "baseline_guidance": {
            "symptom_summary": "Purple specks on leaves expanding to frog-eye spots with tan centers and dark margins.",
            "favorable_conditions": ["Warm temperatures (20-27°C)", "Frequent rains"],
            "monitoring_notes": ["Check for dead wood and mummified fruit in winter"],
            "general_ipm_principles": ["Prune dead twigs and remove mummified fruit", "Protective fungicides"],
        },
    },
    "cedar_apple_rust": {
        "class_label": "cedar_apple_rust",
        "disease_name": "Cedar Apple Rust",
        "taxonomy": {
            "kingdom": "Fungi",
            "phylum": "Basidiomycota",
            "class": "Pucciniomycetes",
            "order": "Pucciniales",
            "family": "Pucciniaceae",
            "genus": "Gymnosporangium",
            "species": "juniperi-virginianae",
        },
        "pathogen": {
            "type": "fungus",
            "scientific_name": "Gymnosporangium juniperi-virginianae",
            "common_description": "Heteroecious rust fungus requiring both juniper/cedar and apple hosts.",
        },
        "host_crops": ["apple"],
        "baseline_guidance": {
            "symptom_summary": "Bright yellow-orange spots on upper leaf surfaces, developing raised tube-like structures on undersides.",
            "favorable_conditions": ["Wet spring weather with temperatures between 10-24°C"],
            "monitoring_notes": ["Inspect leaves 1-2 weeks after petal fall"],
            "general_ipm_principles": ["Remove nearby eastern red cedar trees if practical", "Apply targeted fungicides"],
        },
    },
    "powdery_mildew": {
        "class_label": "powdery_mildew",
        "disease_name": "Powdery Mildew",
        "taxonomy": {
            "kingdom": "Fungi",
            "phylum": "Ascomycota",
            "class": "Leotiomycetes",
            "order": "Erysiphales",
            "family": "Erysiphaceae",
            "genus": "Podosphaera",
            "species": "clandestina",
        },
        "pathogen": {
            "type": "fungus",
            "scientific_name": "Podosphaera spp.",
            "common_description": "Obligate parasite causing white powdery fungal growth on leaves and young shoots.",
        },
        "host_crops": ["cherry", "apple", "grape", "cucurbits"],
        "baseline_guidance": {
            "symptom_summary": "White to grayish powdery coating on leaves, shoots, and fruit.",
            "favorable_conditions": ["High relative humidity without free water", "Shaded canopy"],
            "monitoring_notes": ["Check young succulent leaves and shoot tips"],
            "general_ipm_principles": ["Improve canopy air circulation", "Sulfur or bio-fungicide sprays"],
        },
    },
    "healthy": {
        "class_label": "healthy",
        "disease_name": "No Disease Detected (Healthy)",
        "taxonomy": {
            "kingdom": "Plantae",
            "phylum": "Tracheophyta",
            "class": "Magnoliopsida",
            "order": "Various",
            "family": "Various",
            "genus": "Various",
            "species": "Various",
        },
        "pathogen": {
            "type": "none",
            "scientific_name": "None",
            "common_description": "Plant foliage exhibits normal healthy morphology with no active pathological lesions.",
        },
        "host_crops": ["all"],
        "baseline_guidance": {
            "symptom_summary": "Healthy green foliage, intact cuticle, uniform coloration.",
            "favorable_conditions": ["Balanced soil nutrition and moisture"],
            "monitoring_notes": ["Routine periodic scouting"],
            "general_ipm_principles": ["Maintain regular agronomic care and balanced fertilization"],
        },
    },
    "bacterial_leaf_blight": {
        "class_label": "bacterial_leaf_blight",
        "disease_name": "Bacterial Leaf Blight",
        "taxonomy": {
            "kingdom": "Bacteria",
            "phylum": "Proteobacteria",
            "class": "Gammaproteobacteria",
            "order": "Xanthomonadales",
            "family": "Xanthomonadaceae",
            "genus": "Xanthomonas",
            "species": "oryzae",
        },
        "pathogen": {
            "type": "bacterium",
            "scientific_name": "Xanthomonas oryzae pv. oryzae",
            "common_description": "Vascular bacterial pathogen causing water-soaked to yellowish stripes along leaf margins.",
        },
        "host_crops": ["rice", "paddy"],
        "baseline_guidance": {
            "symptom_summary": "Water-soaked stripes along leaf margins turning yellow to white with wavy margins.",
            "favorable_conditions": ["High temperature (25-34°C)", "High humidity", "Rainstorms and strong winds"],
            "monitoring_notes": ["Scout from tillering to heading stage", "Check leaf tips and margins"],
            "general_ipm_principles": ["Use resistant cultivars", "Avoid excess nitrogen fertilizer", "Drain fields periodically"],
        },
    },
    "rice_blast": {
        "class_label": "rice_blast",
        "disease_name": "Rice Blast",
        "taxonomy": {
            "kingdom": "Fungi",
            "phylum": "Ascomycota",
            "class": "Sordariomycetes",
            "order": "Magnaporthales",
            "family": "Pyriculariaceae",
            "genus": "Magnaporthe",
            "species": "oryzae",
        },
        "pathogen": {
            "type": "fungus",
            "scientific_name": "Magnaporthe oryzae (Pyricularia oryzae)",
            "common_description": "Devastating fungal pathogen causing spindle-shaped lesions with grayish centers and brown borders.",
        },
        "host_crops": ["rice", "paddy"],
        "baseline_guidance": {
            "symptom_summary": "Diamond/spindle-shaped lesions with gray centers and reddish-brown margins.",
            "favorable_conditions": ["Cool nights (17-23°C)", "High humidity (>90%)", "High nitrogen levels"],
            "monitoring_notes": ["Scout leaf collars, nodes, and panicle neck"],
            "general_ipm_principles": ["Plant blast-resistant varieties", "Split nitrogen applications", "Maintain standing water"],
        },
    },
    "sigatoka_leaf_spot": {
        "class_label": "sigatoka_leaf_spot",
        "disease_name": "Sigatoka Leaf Spot",
        "taxonomy": {
            "kingdom": "Fungi",
            "phylum": "Ascomycota",
            "class": "Dothideomycetes",
            "order": "Capnodiales",
            "family": "Mycosphaerellaceae",
            "genus": "Pseudocercospora",
            "species": "fijiensis",
        },
        "pathogen": {
            "type": "fungus",
            "scientific_name": "Pseudocercospora fijiensis / musae",
            "common_description": "Fungal pathogen causing chlorotic specks that expand into dark necrotic streaks with yellow halos.",
        },
        "host_crops": ["banana", "plantain"],
        "baseline_guidance": {
            "symptom_summary": "Reddish-brown specks enlarging into elliptical spots with sunken gray centers and bright yellow halos.",
            "favorable_conditions": ["Warm temperatures (23-28°C)", "High humidity and continuous leaf wetness"],
            "monitoring_notes": ["Scout youngest fully opened leaves (leaves 2 to 4)"],
            "general_ipm_principles": ["De-leafing of severely infected leaves", "Improve plantation drainage", "Mineral oil / bio-fungicide sprays"],
        },
    },
    "sheath_blight": {
        "class_label": "sheath_blight",
        "disease_name": "Sheath Blight",
        "taxonomy": {
            "kingdom": "Fungi",
            "phylum": "Basidiomycota",
            "class": "Agaricomycetes",
            "order": "Cantharellales",
            "family": "Ceratobasidiaceae",
            "genus": "Rhizoctonia",
            "species": "solani",
        },
        "pathogen": {
            "type": "fungus",
            "scientific_name": "Rhizoctonia solani",
            "common_description": "Soil-borne necrotrophic fungus causing greenish-gray oval lesions on leaf sheaths near the waterline.",
        },
        "host_crops": ["rice", "paddy"],
        "baseline_guidance": {
            "symptom_summary": "Oval or snake-skin pattern greenish-gray lesions on leaf sheaths near waterline, spreading upwards.",
            "favorable_conditions": ["High temperature (28-32°C)", "High relative humidity (85-100%)", "Dense planting canopy"],
            "monitoring_notes": ["Inspect lower leaf sheaths from late tillering to panicle initiation"],
            "general_ipm_principles": ["Avoid excessive plant density", "Balanced potassium fertilization", "Field sanitation"],
        },
    },
    "quick_wilt": {
        "class_label": "quick_wilt",
        "disease_name": "Quick Wilt (Foot Rot)",
        "taxonomy": {
            "kingdom": "Chromista",
            "phylum": "Oomycota",
            "class": "Oomycetes",
            "order": "Peronosporales",
            "family": "Peronosporaceae",
            "genus": "Phytophthora",
            "species": "capsici",
        },
        "pathogen": {
            "type": "oomycete",
            "scientific_name": "Phytophthora capsici",
            "common_description": "Oomycete pathogen causing sudden wilting, collar rot, and vine death in black pepper.",
        },
        "host_crops": ["black pepper", "pepper"],
        "baseline_guidance": {
            "symptom_summary": "Dark water-soaked lesions at collar region, rapid foliar yellowing, defoliation, and vine collapse.",
            "favorable_conditions": ["Monsoon season", "Waterlogged soil", "Temperatures 22-28°C with high humidity"],
            "monitoring_notes": ["Inspect collar region and runner shoots after onset of monsoon"],
            "general_ipm_principles": ["Provide good drainage", "Apply Trichoderma enriched organic manure", "Bordeaux mixture drenching"],
        },
    },
}


def _normalize_disease_key(label: str) -> str:
    """Normalize arbitrary model/taxonomy labels to knowledge base keys."""
    raw = label.strip()
    norm = raw.lower().replace(" ", "_").replace("-", "_").replace("(", "").replace(")", "")
    
    # Check exact match
    if norm in DISEASE_KNOWLEDGE_BASE:
        return norm
        
    # Check split on triple underscore (PlantVillage style Crop___Disease)
    if "___" in raw:
        disease_part = raw.split("___")[-1].lower().replace(" ", "_").strip("_")
        if disease_part in DISEASE_KNOWLEDGE_BASE:
            return disease_part
        # Sub-check parts
        for k in DISEASE_KNOWLEDGE_BASE:
            if k in disease_part or disease_part in k:
                return k

    # Check substring containment
    for k in DISEASE_KNOWLEDGE_BASE:
        if k in norm or norm in k:
            return k
            
    # Keywords matching
    keywords = [
        ("cercospora", "cercospora_leaf_spot"),
        ("gray_leaf", "cercospora_leaf_spot"),
        ("common_rust", "common_rust"),
        ("rust", "common_rust"),
        ("northern_leaf", "northern_leaf_blight"),
        ("blight", "bacterial_leaf_blight"),
        ("scab", "apple_scab"),
        ("black_rot", "black_rot"),
        ("cedar", "cedar_apple_rust"),
        ("powdery", "powdery_mildew"),
        ("mildew", "powdery_mildew"),
        ("healthy", "healthy"),
        ("sigatoka", "sigatoka_leaf_spot"),
        ("sheath", "sheath_blight"),
        ("blast", "rice_blast"),
        ("wilt", "quick_wilt"),
    ]
    for kw, key in keywords:
        if kw in norm:
            return key

    return norm


def get_disease_metadata(class_label: str) -> Dict[str, Any]:
    """Retrieve structured pathology metadata for a detected class."""
    if not isinstance(class_label, str):
        raise TypeError(f"class_label must be a string, got {type(class_label).__name__}")
    if not class_label or not class_label.strip():
        raise ValueError("class_label cannot be empty or whitespace-only")

    key = _normalize_disease_key(class_label)
    if key not in DISEASE_KNOWLEDGE_BASE:
        # Generate safe fallback pathology descriptor for unknown classes
        clean_title = class_label.replace("___", " ").replace("_", " ").title()
        return {
            "class_label": class_label,
            "disease_name": clean_title,
            "taxonomy": {
                "kingdom": "Unknown",
                "phylum": "Unknown",
                "class": "Unknown",
                "order": "Unknown",
                "family": "Unknown",
                "genus": "Unknown",
                "species": "spp.",
            },
            "pathogen": {
                "type": "unclassified",
                "scientific_name": clean_title,
                "common_description": f"Field observation of {clean_title} awaiting expert laboratory confirmation.",
            },
            "host_crops": ["General Crops"],
            "baseline_guidance": {
                "symptom_summary": f"Observed lesions indicative of {clean_title}.",
                "favorable_conditions": ["Elevated humidity and prolonged leaf wetness"],
                "monitoring_notes": ["Isolate affected plants and monitor surrounding crop rows"],
                "general_ipm_principles": ["Consult district agricultural officer for verified chemical and biological advisory"],
            },
        }

    result = DISEASE_KNOWLEDGE_BASE[key].copy()
    if "host_crops" in result:
        result["host_crops"] = [c.title() for c in result["host_crops"]]
    return result



def list_available_diseases() -> List[str]:
    """
    Return a list of all disease class labels available in the knowledge base.

    Returns:
        List of class_label strings

    Example:
        >>> diseases = list_available_diseases()
        >>> "late_blight" in diseases
        True
    """
    return list(DISEASE_KNOWLEDGE_BASE.keys())


def is_disease_known(class_label: str) -> bool:
    """
    Check if a disease class label exists in the knowledge base.

    Args:
        class_label: The disease class label to check

    Returns:
        True if the class label exists, False otherwise

    Example:
        >>> is_disease_known("late_blight")
        True
        >>> is_disease_known("unknown_disease")
        False
    """
    if not isinstance(class_label, str) or not class_label.strip():
        return False
    return class_label in DISEASE_KNOWLEDGE_BASE


def is_priority_disease(class_label: str) -> bool:
    """Check if a disease is flagged as a surveillance priority."""
    if not isinstance(class_label, str):
        return False
    normalized = class_label.lower().replace(" ", "_")
    return normalized in PRIORITY_DISEASES or any(p in normalized for p in PRIORITY_DISEASES)


list_supported_diseases = list_available_diseases