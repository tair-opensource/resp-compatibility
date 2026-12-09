"""Self-contained inline SVG logos for all open-source RESP engines and cloud providers.

All logos are crisp, zero-dependency vector SVGs (viewBox 0 0 24 24) that render
sharply on HiDPI screens in both light and dark themes without external CDN calls.
"""

from __future__ import annotations

from typing import Dict

# Open-source engine logos (inner SVG markup inside a 24x24 viewBox)
OSS_LOGOS: Dict[str, str] = {
    # Valkey: geometric indigo/violet V-shield / prism mark
    "valkey": (
        '<path d="M12 2L3.5 6.8v10.4L12 22l8.5-4.8V6.8L12 2z" fill="#3042B8" opacity=".14"/>'
        '<path d="M12 2.4L4 7v10l8 4.6 8-4.6V7l-8-4.6z" fill="none" stroke="#3B52D9" stroke-width="1.8" stroke-linejoin="round"/>'
        '<path d="M7.6 8.6L12 16.8l4.4-8.2h-2.5L12 12.6 10.1 8.6H7.6z" fill="#3B52D9"/>'
        '<circle cx="12" cy="7.2" r="1.35" fill="#6D83FF"/>'
    ),
    # Redis: iconic crimson stacked 3D diamond/cube layers
    "redis": (
        '<path d="M12 14.4L3 10.6v3.2L12 17.6l9-3.8v-3.2L12 14.4z" fill="#A41E11"/>'
        '<path d="M12 18.2L3 14.4v2.8L12 21l9-3.8v-2.8l-9 3.8z" fill="#8B160C"/>'
        '<path d="M12 3.2L3 7.1 12 11l9-3.9L12 3.2z" fill="#DC382D"/>'
        '<path d="M12 11L3 7.1v3.1L12 14.1l9-3.9V7.1L12 11z" fill="#C62828"/>'
        '<polygon points="12,5.3 14.2,6.4 12,7.5 9.8,6.4" fill="#FFFFFF"/>'
        '<circle cx="7.6" cy="7.1" r="0.95" fill="#FFFFFF"/>'
        '<circle cx="16.4" cy="7.1" r="0.95" fill="#FFFFFF"/>'
    ),
    # Dragonfly: electric indigo-cyan symmetrical wings
    "dragonfly": (
        '<path d="M12 10.8C9.8 6.4 5.2 4.5 2.8 6.4c-1.1.9-.6 2.8 1.4 3.6 2.2.9 5.2.8 7.8.8z" fill="#6366F1"/>'
        '<path d="M12 10.8c2.2-4.4 6.8-6.3 9.2-4.4 1.1.9.6 2.8-1.4 3.6-2.2.9-5.2.8-7.8.8z" fill="#818CF8"/>'
        '<path d="M12 12.2c-2.4.3-6.2 1.1-7.4 3-.7 1.1.2 2.4 1.9 2.1 2.2-.4 4.1-2.4 5.5-5.1z" fill="#06B6D4"/>'
        '<path d="M12 12.2c2.4.3 6.2 1.1 7.4 3 .7 1.1-.2 2.4-1.9 2.1-2.2-.4-4.1-2.4-5.5-5.1z" fill="#22D3EE"/>'
        '<rect x="11.1" y="5.2" width="1.8" height="14.2" rx="0.9" fill="#312E81"/>'
        '<circle cx="12" cy="5.2" r="1.5" fill="#4F46E5"/>'
    ),
    # Microsoft Garnet: faceted crimson-ruby crystal gem
    "garnet": (
        '<polygon points="12,2.2 20,7.2 20,16.8 12,21.8 4,16.8 4,7.2" fill="#BE123C"/>'
        '<polygon points="12,2.2 20,7.2 12,10.5 4,7.2" fill="#FB7185"/>'
        '<polygon points="12,10.5 20,7.2 20,16.8 12,21.8" fill="#9F1239"/>'
        '<polygon points="12,10.5 16.5,8.6 16.5,15.2 12,17.8 7.5,15.2 7.5,8.6" fill="#E11D48" opacity=".85"/>'
        '<polygon points="12,5.6 15.2,7.5 12,9.2 8.8,7.5" fill="#FFE4E6" opacity=".9"/>'
    ),
    # KeyDB: crisp crimson key emblem
    "keydb": (
        '<circle cx="8.6" cy="12" r="5.2" fill="#E11D48"/>'
        '<circle cx="8.6" cy="12" r="2.2" fill="#FFFFFF"/>'
        '<path d="M13 10.6h8.2v2.8h-1.8v2.2h-2.4v-2.2H15v1.6h-2v-4.4z" fill="#BE123C"/>'
    ),
    # Apache Kvrocks: layered cobalt rock/storage strata
    "kvrocks": (
        '<polygon points="12,2.5 21,7.5 12,12.2 3,7.5" fill="#3B82F6"/>'
        '<polygon points="3,7.5 12,12.2 12,21.5 3,16.5" fill="#1D4ED8"/>'
        '<polygon points="21,7.5 12,12.2 12,21.5 21,16.5" fill="#2563EB"/>'
        '<path d="M6 12.2l6 3.2 6-3.2" fill="none" stroke="#DBEAFE" stroke-width="1.5" stroke-linecap="round"/>'
        '<path d="M7.5 7.4L12 5l4.5 2.4L12 9.8 7.5 7.4z" fill="#93C5FD"/>'
    ),
    # Pika: amber lightning bolt inside rounded tile
    "pika": (
        '<rect x="2.5" y="2.5" width="19" height="19" rx="5" fill="#FEF3C7" stroke="#F59E0B" stroke-width="1.5"/>'
        '<polygon points="13.2,4.8 6.8,13.1 11.4,13.1 10.2,19.4 17.2,10.7 12.6,10.7" fill="#D97706"/>'
    ),
    # Redict: terracotta-orange key-value dictionary badge
    "redict": (
        '<rect x="3" y="3" width="18" height="18" rx="4.5" fill="#EA580C"/>'
        '<path d="M7.5 7.5h5.2a3 3 0 010 6H9.8v3H7.5v-9zm2.3 2v2h2.7a1 1 0 000-2H9.8z" fill="#FFFFFF"/>'
        '<circle cx="16.4" cy="15.8" r="1.7" fill="#FED7AA"/>'
    ),
}

# Cloud provider logos (inner SVG markup inside a 24x24 viewBox)
CLOUD_LOGOS: Dict[str, str] = {
    # Alibaba Cloud: iconic orange bracket cloud [- ]
    "aliyun": (
        '<path d="M5.8 6.5h3.4v2.3H6.6c-.8 0-1.4.6-1.4 1.4v3.6c0 .8.6 1.4 1.4 1.4h2.6v2.3H5.8A3.3 3.3 0 012.5 14.2v-4.4a3.3 3.3 0 013.3-3.3z" fill="#FF6A00"/>'
        '<path d="M18.2 6.5h-3.4v2.3h2.6c.8 0 1.4.6 1.4 1.4v3.6c0 .8-.6 1.4-1.4 1.4h-2.6v2.3h3.4a3.3 3.3 0 003.3-3.3V9.8a3.3 3.3 0 00-3.3-3.3z" fill="#FF6A00"/>'
        '<rect x="8.3" y="10.8" width="7.4" height="2.4" rx="1.2" fill="#FF6A00"/>'
    ),
    # AWS: classic cloud/cube + orange smile arrow
    "aws": (
        '<path d="M5.2 12.2l2.1-6.2h2l2.1 6.2H9.6l-.4-1.3H7.3l-.4 1.3H5.2zm2.5-2.7h1.1l-.55-1.9-.55 1.9z" fill="#232F3E"/>'
        '<path d="M12.2 6h1.6l.8 4 .9-4h1.4l.9 4 .8-4h1.6l-1.5 6.2h-1.6l-.9-3.9-.9 3.9h-1.6L12.2 6z" fill="#232F3E"/>'
        '<path d="M4.2 15.6c2.6 2 6.2 3 9.7 2.4 1.9-.3 3.6-1.1 5-2.1" fill="none" stroke="#FF9900" stroke-width="2" stroke-linecap="round"/>'
        '<path d="M17.4 15.2l2.5.1-.8 2.4" fill="none" stroke="#FF9900" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>'
    ),
    # Microsoft Azure: classic blue folded-A geometric prism
    "azure": (
        '<polygon points="10.8,3.2 4.2,17.8 8.4,17.8 12.9,7.6" fill="#0078D4"/>'
        '<polygon points="13.2,4.2 9.4,13.6 14.3,16.4 8.2,19.8 20.2,19.8" fill="#50E6FF"/>'
        '<polygon points="13.2,4.2 15.8,19.8 20.2,19.8" fill="#005BA1"/>'
    ),
    # Google Cloud: classic 4-color cloud mark
    "gcp": (
        '<path d="M15.8 9.2A5.1 5.1 0 006.4 10.6" fill="none" stroke="#EA4335" stroke-width="2.6" stroke-linecap="round"/>'
        '<path d="M15.8 9.2h1.3a3.7 3.7 0 010 7.4h-2.5" fill="none" stroke="#4285F4" stroke-width="2.6" stroke-linecap="round"/>'
        '<path d="M14.6 16.6H7.2a3.3 3.3 0 01-2.5-1.1" fill="none" stroke="#34A853" stroke-width="2.6" stroke-linecap="round"/>'
        '<path d="M4.7 15.5a3.3 3.3 0 011.7-4.9" fill="none" stroke="#FBBC05" stroke-width="2.6" stroke-linecap="round"/>'
    ),
    # Tencent Cloud: iconic vibrant cyan-blue dual cloud curve
    "tencent": (
        '<path d="M7.6 17.8h9.2a4.2 4.2 0 00.7-8.3A5.4 5.4 0 007.2 8.2a4.6 4.6 0 00.4 9.6z" fill="#00A4FF"/>'
        '<path d="M8.8 14.8h6.4a2.2 2.2 0 00.3-4.3 3 3 0 00-5.6-.7 2.5 2.5 0 00-1.1 5z" fill="#FFFFFF" opacity=".92"/>'
        '<path d="M10.4 13.4h3.6a1.1 1.1 0 000-2.2h-.3a1.6 1.6 0 00-3 .3 1.1 1.1 0 00-.3 1.9z" fill="#0052D9"/>'
    ),
    # Volcengine (火山引擎): dynamic volcanic blue/red faceted prism peak
    "volcengine": (
        '<polygon points="12,3 3.2,18.8 9.2,18.8 12,13.6" fill="#1664FF"/>'
        '<polygon points="12,3 20.8,18.8 14.8,18.8 12,13.6" fill="#FF3B30"/>'
        '<polygon points="12,9.2 7.6,18.8 16.4,18.8" fill="#00C4FF" opacity=".88"/>'
        '<polygon points="12,13.2 9.8,18.8 14.2,18.8" fill="#FFFFFF"/>'
    ),
    # Huawei Cloud: classic crimson fan petals
    "huawei": (
        '<path d="M12 15.8c-1.5-3.2-2.2-7.1-.7-10.5.4-.8 1-.8 1.4 0 1.5 3.4.8 7.3-.7 10.5z" fill="#CF0A2C"/>'
        '<path d="M11.3 16.2c-3.1-2-6.1-5.2-6.3-8.6-.1-.8.5-1.1 1.2-.7 2.7 1.7 4.4 5.3 5.1 9.3z" fill="#CF0A2C"/>'
        '<path d="M12.7 16.2c3.1-2 6.1-5.2 6.3-8.6.1-.8-.5-1.1-1.2-.7-2.7 1.7-4.4 5.3-5.1 9.3z" fill="#CF0A2C"/>'
        '<path d="M10.8 17c-3.3-.2-6.6-1.4-8.3-3.6-.5-.6-.2-1.2.6-1.2 2.9.2 5.7 2 7.7 4.8z" fill="#E60012"/>'
        '<path d="M13.2 17c3.3-.2 6.6-1.4 8.3-3.6.5-.6.2-1.2-.6-1.2-2.9.2-5.7 2-7.7 4.8z" fill="#E60012"/>'
    ),
    # Generic open-source badge icon
    "opensource": (
        '<circle cx="12" cy="12" r="8.5" fill="none" stroke="#0EA5E9" stroke-width="2.2"/>'
        '<circle cx="12" cy="12" r="3.2" fill="#0EA5E9"/>'
        '<path d="M10.8 15l-1.6 5.2M13.2 15l1.6 5.2" stroke="#0EA5E9" stroke-width="1.8" stroke-linecap="round"/>'
    ),
}

ALL_LOGOS: Dict[str, str] = {**OSS_LOGOS, **CLOUD_LOGOS}

# Official raster/avatar logos for specific brands (falls back to ALL_LOGOS inline SVG if offline)
IMAGE_LOGOS: Dict[str, str] = {
    "valkey": "https://avatars.githubusercontent.com/u/164458127?s=60&v=4",
    "garnet": "https://avatars.githubusercontent.com/u/6154722?s=60&v=4",
}

PROVIDER_META: Dict[str, Dict[str, str]] = {
    "opensource": {"label": "Open Source", "color": "#0284c7", "bg": "rgba(2,132,199,0.09)"},
    "aliyun": {"label": "Alibaba Cloud", "color": "#ea580c", "bg": "rgba(255,106,0,0.10)"},
    "aws": {"label": "AWS", "color": "#d97706", "bg": "rgba(255,153,0,0.12)"},
    "azure": {"label": "Microsoft Azure", "color": "#0078d4", "bg": "rgba(0,120,212,0.10)"},
    "gcp": {"label": "Google Cloud", "color": "#2563eb", "bg": "rgba(66,133,244,0.10)"},
    "tencent": {"label": "Tencent Cloud", "color": "#0284c7", "bg": "rgba(0,164,255,0.11)"},
    "volcengine": {"label": "Volcengine", "color": "#1664ff", "bg": "rgba(22,100,255,0.10)"},
    "huawei": {"label": "Huawei Cloud", "color": "#cf0a2c", "bg": "rgba(207,10,44,0.10)"},
}

OSS_REPO_URLS: Dict[str, str] = {
    "valkey": "https://github.com/valkey-io/valkey",
    "redis": "https://github.com/redis/redis",
    "dragonfly": "https://github.com/dragonflydb/dragonfly",
    "garnet": "https://github.com/microsoft/garnet",
    "keydb": "https://github.com/Snapchat/KeyDB",
    "kvrocks": "https://github.com/apache/kvrocks",
    "pika": "https://github.com/OpenAtomFoundation/pika",
    "redict": "https://codeberg.org/redict/redict",
}

CLOUD_PRODUCT_URLS: Dict[str, str] = {
    "aliyun": "https://www.alibabacloud.com/product/tair",
    "tencent": "https://www.tencentcloud.com/products/redis",
    "volcengine": "https://www.volcengine.com/product/redis",
    "aws": "https://aws.amazon.com/elasticache/",
    "azure": "https://azure.microsoft.com/en-us/products/cache",
    "gcp": "https://cloud.google.com/memorystore",
    "huawei": "https://www.huaweicloud.com/intl/en-us/product/dcs.html",
}


def resolve_product_url(product: str, provider: str = "opensource") -> str:
    """Return the official GitHub repo URL (for OSS) or cloud product page URL."""
    prov = (provider or "opensource").lower()
    if prov != "opensource" and prov in CLOUD_PRODUCT_URLS:
        return CLOUD_PRODUCT_URLS[prov]
    key = resolve_product_logo_key(product, provider)
    return OSS_REPO_URLS.get(key) or CLOUD_PRODUCT_URLS.get(key) or ""


def resolve_product_logo_key(product: str, provider: str = "opensource") -> str:
    """Map a product identifier + provider to its canonical logo key."""
    prov = (provider or "opensource").lower()
    if prov in CLOUD_LOGOS and prov != "opensource":
        return prov
    p = (product or "").lower()
    if "valkey" in p:
        return "valkey"
    if "dragonfly" in p:
        return "dragonfly"
    if "garnet" in p:
        return "garnet"
    if "keydb" in p:
        return "keydb"
    if "kvrocks" in p:
        return "kvrocks"
    if "pika" in p:
        return "pika"
    if "redict" in p:
        return "redict"
    if "volc" in p:
        return "volcengine"
    if "tencent" in p:
        return "tencent"
    if "aliyun" in p or "tair" in p or "alibaba" in p:
        return "aliyun"
    if "aws" in p or "elasticache" in p:
        return "aws"
    if "azure" in p:
        return "azure"
    if "gcp" in p or "google" in p or "memorystore" in p:
        return "gcp"
    if "huawei" in p:
        return "huawei"
    if "redis" in p:
        return "redis"
    return "opensource"


def render_logo_svg(key: str, size: int = 24, css_class: str = "brand-svg") -> str:
    """Return a crisp brand logo (official <img> when configured, else inline <svg>)."""
    img_url = IMAGE_LOGOS.get(key)
    if img_url:
        return (
            f'<img class="{css_class}" src="{img_url}" width="{size}" height="{size}" '
            f'alt="{key}" loading="lazy" decoding="async" '
            f'style="width:{size}px;height:{size}px;border-radius:6px;object-fit:contain;display:block" />'
        )
    inner = ALL_LOGOS.get(key) or ALL_LOGOS["opensource"]
    return (
        f'<svg class="{css_class}" width="{size}" height="{size}" viewBox="0 0 24 24" '
        f'fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">{inner}</svg>'
    )
