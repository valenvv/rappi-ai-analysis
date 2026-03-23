"""
context.py
Diccionario de dominio de negocio inyectado al LLM como contexto.
Decisión: centralizar aquí toda la semántica de negocio para que el prompt
sea siempre consistente y fácil de mantener.
"""

METRIC_CONTEXT = {
    "% PRO Users Who Breakeven": {
        "description": "Usuarios Pro cuyo valor generado cubre el costo de membresía / Total usuarios Pro",
        "direction": "higher_is_better",
        "format": "percentage",
        "alias": ["pro breakeven", "usuarios pro rentables"],
    },
    "% Restaurants Sessions With Optimal Assortment": {
        "description": "Sesiones con mínimo 40 restaurantes disponibles / Total sesiones",
        "direction": "higher_is_better",
        "format": "percentage",
        "alias": ["assortment", "surtido restaurantes", "optimal assortment"],
    },
    "Gross Profit UE": {
        "description": "Margen bruto / Total órdenes (en unidades monetarias)",
        "direction": "higher_is_better",
        "format": "numeric",
        "alias": ["gross profit", "gp", "margen bruto", "gpue"],
    },
    "Lead Penetration": {
        "description": "Tiendas habilitadas en Rappi / (Prospectos + Habilitadas + Salidas). Mide cobertura de mercado.",
        "direction": "higher_is_better",
        "format": "percentage",
        "alias": ["lead penetration", "penetración", "cobertura tiendas"],
    },
    "MLTV Top Verticals Adoption": {
        "description": "Usuarios con órdenes en múltiples verticales (restaurantes, super, pharmacy, liquors) / Total usuarios",
        "direction": "higher_is_better",
        "format": "percentage",
        "alias": ["mltv", "vertical adoption", "adopción verticales"],
    },
    "Non-Pro PTC > OP": {
        "description": "Conversión de usuarios No-Pro de Proceed to Checkout a Order Placed",
        "direction": "higher_is_better",
        "format": "percentage",
        "alias": ["non-pro conversion", "ptc op", "conversión no pro"],
    },
    "Perfect Orders": {
        "description": "Órdenes sin cancelaciones, defectos ni demoras / Total órdenes. Indicador clave de calidad operacional.",
        "direction": "higher_is_better",
        "format": "percentage",
        "alias": ["perfect order", "ordenes perfectas", "calidad"],
    },
    "Pro Adoption (Last Week Status)": {
        "description": "Usuarios con suscripción Pro / Total usuarios de Rappi",
        "direction": "higher_is_better",
        "format": "percentage",
        "alias": ["pro adoption", "adopción pro", "suscriptores pro"],
    },
    "Restaurants Markdowns / GMV": {
        "description": "Descuentos totales en restaurantes / GMV Restaurantes. Mide presión promocional.",
        "direction": "lower_is_better",
        "format": "percentage",
        "alias": ["markdowns", "descuentos", "markdowns gmv"],
    },
    "Restaurants SS > ATC CVR": {
        "description": "Conversión en restaurantes de Select Store a Add to Cart",
        "direction": "higher_is_better",
        "format": "percentage",
        "alias": ["atc cvr", "add to cart", "conversión restaurantes"],
    },
    "Restaurants SST > SS CVR": {
        "description": "Usuarios que seleccionan una tienda específica de restaurantes luego de ver la lista",
        "direction": "higher_is_better",
        "format": "percentage",
        "alias": ["sst ss cvr restaurantes", "selección restaurante"],
    },
    "Retail SST > SS CVR": {
        "description": "Usuarios que seleccionan una tienda específica de supermercados luego de ver la lista",
        "direction": "higher_is_better",
        "format": "percentage",
        "alias": ["sst ss cvr retail", "selección super"],
    },
    "Turbo Adoption": {
        "description": "Usuarios que compran en Turbo (servicio fast) / Usuarios con tiendas turbo disponibles",
        "direction": "higher_is_better",
        "format": "percentage",
        "alias": ["turbo", "adopción turbo", "fast delivery"],
    },
}

BUSINESS_GLOSSARY = """
GLOSARIO DE NEGOCIO RAPPI:
- Zonas problemáticas: zonas donde Perfect Orders < mediana del país O Gross Profit UE < mediana del país
- Zonas de alto potencial: alto volumen de órdenes pero métricas operacionales por debajo de la mediana
- Wealthy: zonas de alto poder adquisitivo
- Non Wealthy: zonas de menor poder adquisitivo
- High Priority: zonas estratégicas con mayor inversión y foco operacional
- Prioritized: zonas con foco operacional medio
- Not Prioritized: zonas sin foco operacional activo
- L0W: semana actual, L1W: semana pasada, L8W: hace 8 semanas
- Deterioro: métrica decrece semana a semana (para métricas higher_is_better)
- Anomalía: cambio > 10% entre dos semanas consecutivas
"""

COUNTRIES = ["AR", "BR", "CL", "CO", "CR", "EC", "MX", "PE", "UY"]

WEEK_LABELS = ["L8W", "L7W", "L6W", "L5W", "L4W", "L3W", "L2W", "L1W", "L0W"]

SUGGESTED_QUERIES = [
    "¿Cuáles son las 5 zonas con mayor Lead Penetration esta semana?",
    "Compara Perfect Orders entre zonas Wealthy y Non Wealthy en Colombia",
    "¿Qué zonas tienen alto Lead Penetration pero bajo Perfect Orders?",
    "¿Cuál es el promedio de Gross Profit UE por país?",
    "¿Cuáles son las zonas con tendencia preocupante en Perfect Orders?",
    "Muestra la evolución de Lead Penetration en Chapinero las últimas 8 semanas",
    "¿Qué zonas crecen más en órdenes en las últimas 5 semanas?",
    "¿Cuáles son las zonas problemáticas en México?",
]
"""
context.py
Diccionario de dominio de negocio inyectado al LLM como contexto.
Decisión: centralizar aquí toda la semántica de negocio para que el prompt
sea siempre consistente y fácil de mantener.
"""

METRIC_CONTEXT = {
    "% PRO Users Who Breakeven": {
        "description": "Usuarios Pro cuyo valor generado cubre el costo de membresía / Total usuarios Pro",
        "direction": "higher_is_better",
        "format": "percentage",
        "alias": ["pro breakeven", "usuarios pro rentables"],
    },
    "% Restaurants Sessions With Optimal Assortment": {
        "description": "Sesiones con mínimo 40 restaurantes disponibles / Total sesiones",
        "direction": "higher_is_better",
        "format": "percentage",
        "alias": ["assortment", "surtido restaurantes", "optimal assortment"],
    },
    "Gross Profit UE": {
        "description": "Margen bruto / Total órdenes (en unidades monetarias)",
        "direction": "higher_is_better",
        "format": "numeric",
        "alias": ["gross profit", "gp", "margen bruto", "gpue"],
    },
    "Lead Penetration": {
        "description": "Tiendas habilitadas en Rappi / (Prospectos + Habilitadas + Salidas). Mide cobertura de mercado.",
        "direction": "higher_is_better",
        "format": "percentage",
        "alias": ["lead penetration", "penetración", "cobertura tiendas"],
    },
    "MLTV Top Verticals Adoption": {
        "description": "Usuarios con órdenes en múltiples verticales (restaurantes, super, pharmacy, liquors) / Total usuarios",
        "direction": "higher_is_better",
        "format": "percentage",
        "alias": ["mltv", "vertical adoption", "adopción verticales"],
    },
    "Non-Pro PTC > OP": {
        "description": "Conversión de usuarios No-Pro de Proceed to Checkout a Order Placed",
        "direction": "higher_is_better",
        "format": "percentage",
        "alias": ["non-pro conversion", "ptc op", "conversión no pro"],
    },
    "Perfect Orders": {
        "description": "Órdenes sin cancelaciones, defectos ni demoras / Total órdenes. Indicador clave de calidad operacional.",
        "direction": "higher_is_better",
        "format": "percentage",
        "alias": ["perfect order", "ordenes perfectas", "calidad"],
    },
    "Pro Adoption (Last Week Status)": {
        "description": "Usuarios con suscripción Pro / Total usuarios de Rappi",
        "direction": "higher_is_better",
        "format": "percentage",
        "alias": ["pro adoption", "adopción pro", "suscriptores pro"],
    },
    "Restaurants Markdowns / GMV": {
        "description": "Descuentos totales en restaurantes / GMV Restaurantes. Mide presión promocional.",
        "direction": "lower_is_better",
        "format": "percentage",
        "alias": ["markdowns", "descuentos", "markdowns gmv"],
    },
    "Restaurants SS > ATC CVR": {
        "description": "Conversión en restaurantes de Select Store a Add to Cart",
        "direction": "higher_is_better",
        "format": "percentage",
        "alias": ["atc cvr", "add to cart", "conversión restaurantes"],
    },
    "Restaurants SST > SS CVR": {
        "description": "Usuarios que seleccionan una tienda específica de restaurantes luego de ver la lista",
        "direction": "higher_is_better",
        "format": "percentage",
        "alias": ["sst ss cvr restaurantes", "selección restaurante"],
    },
    "Retail SST > SS CVR": {
        "description": "Usuarios que seleccionan una tienda específica de supermercados luego de ver la lista",
        "direction": "higher_is_better",
        "format": "percentage",
        "alias": ["sst ss cvr retail", "selección super"],
    },
    "Turbo Adoption": {
        "description": "Usuarios que compran en Turbo (servicio fast) / Usuarios con tiendas turbo disponibles",
        "direction": "higher_is_better",
        "format": "percentage",
        "alias": ["turbo", "adopción turbo", "fast delivery"],
    },
}

BUSINESS_GLOSSARY = """
GLOSARIO DE NEGOCIO RAPPI:
- Zonas problemáticas: zonas donde Perfect Orders < mediana del país O Gross Profit UE < mediana del país
- Zonas de alto potencial: alto volumen de órdenes pero métricas operacionales por debajo de la mediana
- Wealthy: zonas de alto poder adquisitivo
- Non Wealthy: zonas de menor poder adquisitivo
- High Priority: zonas estratégicas con mayor inversión y foco operacional
- Prioritized: zonas con foco operacional medio
- Not Prioritized: zonas sin foco operacional activo
- L0W: semana actual, L1W: semana pasada, L8W: hace 8 semanas
- Deterioro: métrica decrece semana a semana (para métricas higher_is_better)
- Anomalía: cambio > 10% entre dos semanas consecutivas
"""

COUNTRIES = ["AR", "BR", "CL", "CO", "CR", "EC", "MX", "PE", "UY"]

WEEK_LABELS = ["L8W", "L7W", "L6W", "L5W", "L4W", "L3W", "L2W", "L1W", "L0W"]

SUGGESTED_QUERIES = [
    "¿Cuáles son las 5 zonas con mayor Lead Penetration esta semana?",
    "Compara Perfect Orders entre zonas Wealthy y Non Wealthy en Colombia",
    "¿Qué zonas tienen alto Lead Penetration pero bajo Perfect Orders?",
    "¿Cuál es el promedio de Gross Profit UE por país?",
    "¿Cuáles son las zonas con tendencia preocupante en Perfect Orders?",
    "Muestra la evolución de Lead Penetration en Chapinero las últimas 8 semanas",
    "¿Qué zonas crecen más en órdenes en las últimas 5 semanas?",
    "¿Cuáles son las zonas problemáticas en México?",
]