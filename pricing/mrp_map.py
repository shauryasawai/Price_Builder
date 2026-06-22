"""Maps a product to its MRP (= Selling Price / MSP from product_pricing.xlsx)
by matching the product's subcategory/example name to the website slug.
Used by load_cogs and views so the MRP lives in the database/API.
"""
import re

PRICE_BY_SLUG = {
    'frido-vajra-gaming-chair': 49000,
    'frido-ergo-luxe-executive-chair': 36999,
    'frido-ergoluxe-electric-standing-desk': 36999,
    'frido-aeroluxe-massage-chair': 29990,
    'frido-smart-recliner-mattress': 28999,
    'frido-ergoluxe-monitor-arm-dual': 27999,
    'frido-embrace-ergo-chair': 25999,
    'frido-3d-posture-plus-ergonomic-chair': 19999,
    'frido-autofold-travel-stroller': 17999,
    'frido-aeromesh-ergo-chair': 15999,
    'frido-ergoluxe-monitor-arm-single': 14999,
    'frido-aeromesh-classic-ergo-chair': 12999,
    'frido-portable-standing-desk': 10999,
    'frido-aeromesh-classic-ergo-chair-without-headrest': 10999,
    'frido-standing-desk-converter': 7999,
    'frido-glide-ergo-chair': 7999,
    'wedge-cushion-lap-desk-pillow': 4999,
    'gift-for-mom-to-be': 4999,
    'work-from-home-combo': 4599,
    'frido-comfort-formal-shoes': 4499,
    'frido-ultimate-mattress-topper-pdp': 4199,
    'frido-active-casual-sneakers-mens': 3999,
    'frido-active-casual-sneakers-womens': 3999,
    'gift-for-her': 3999,
    'frido-womens-arch-support-wedge-sandals': 3999,
    'diwali-comfort-box': 3999,
    'frido-five-finger-neck-massager': 3999,
    'frido-premium-car-comfort-bundle': 3999,
    'frido-cloud-seating-combo': 3599,
    'frido-active-walking-shoes-mens': 3499,
    'frido-active-walking-shoes-womens': 3499,
    'pillow-trial-pack-combo': 3299,
    'frido-ultimate-lap-desk-pillow': 3299,
    'frido-adjustable-wedge-max-cushion': 3299,
    'bestseller-combo': 3199,
    'frido-maternity-pillow-bundle-plus': 3099,
    'sleep-essentials': 2999,
    'frido-maternity-u-shaped-pillow': 2999,
    'frido-latex-pillow': 2999,
    'ultimate-car-comfort-bundle': 2999,
    'frido-travel-gift-bundle': 2999,
    'frido-ultimate-pro-seating-combo-1': 2999,
    'the-frido-wallet': 2999,
    'frido-cuddle-sleep-pillow': 2999,
    'gift-for-him': 2999,
    'cozy-wedge-combo': 2799,
    'frido-wedge-plus-neck-rest-pillow': 2699,
    'ultimate-flat-feet-combo': 2599,
    'frido-electric-heating-belt': 2599,
    'car-comfort-box': 2499,
    'frido-orthotis-posture-corrector-seat': 2499,
    'frido-ultimate-wedge-plus-max-cushion': 2499,
    'frido-mens-comfort-dual-strap-sandals': 2499,
    'frido-maternity-pillow-plus': 2499,
    'frido-puneri-arch-comfort-sandal': 2499,
    'complete-neck-support-combo': 2399,
    'frido-mens-cloud-comfort-sandal': 2399,
    'frido-barefoot-sock-shoe': 2299,
    'frido-xl-coccyx-seat-cushion': 2299,
    'frido-leg-elevation-pillow': 2199,
    'frido-plantar-fasciitis-combo': 2199,
    'frido-ultimate-wedge-plus-cushion': 2199,
    'frido-cloud-comfort-shoes-with-lace': 2199,
    'frido-cloud-comfort-slip-on-shoes': 2199,
    'frido-maternity-pillow-bundle': 2199,
    'frido-womens-cloud-comfort-shoes-slip-ons': 2199,
    'frido-womens-cloud-comfort-shoes-lace-ups': 2199,
    'frido-orthotics-toe-ring-sandals': 1999,
    'frido-puneri-chappal-men': 1999,
    'frido-kids-cloud-comfort-shoes-lace-ups': 1999,
    'frido-womens-arch-comfort-sandals': 1999,
    'frido-x-hrx-barefoot-sock-shoe-pro': 1999,
    'frido-puneri-chappal-women': 1999,
    'frido-unisex-orthotics-v-strap-sandals': 1999,
    'frido-cervical-butterfly-pillow': 1999,
    'frido-slim-coccyx-seat-cushion': 1999,
    'frido-cloud-backrest-cushion': 1999,
    'frido-ultimate-car-pillow-combo': 1999,
    'daily-car-comfort-duo': 1999,
    'frido-orthotics-dual-strap-sandals': 1999,
    'frido-womens-ethnic-comfort-flat-sandal': 1899,
    'frido-cloud-seat-cushion': 1899,
    'frido-womens-cloud-comfort-sandal-toeless': 1899,
    'frido-cloud-comfort-sandal': 1899,
    'frido-orthotics-bunion-corrector': 1899,
    'frido-premium-car-wedge-seat-cushion': 1799,
    'frido-arch-support-insole-rigid-3': 1799,
    'frido-cramp-heating-belt': 1799,
    'frido-premium-car-back-rest-cushion': 1799,
    'frido-ultimate-pro-posture-corrector': 1799,
    'frido-ultimate-lumbar-support-cushion': 1699,
    'frido-ultimate-wedge-cushion': 1699,
    'frido-travel-sleep-combo': 1699,
    'frido-travel-neck-pillow': 1699,
    'frido-ultimate-office-neck-rest-pillow': 1699,
    'frido-ultimate-socket-seat-cushion': 1699,
    'frido-ultimate-neck-contour-cervical-plus-pillow': 1699,
    'frido-ultimate-neck-friendly-pillow': 1699,
    'frido-anti-slip-bath-mat': 1699,
    'frido-ultimate-pro-seat-cushion': 1699,
    'frido-womens-comfort-flat-sandal': 1599,
    'frido-school-shoes': 1599,
    'frido-cold-hot-therapy-cap': 1599,
    'frido-orthotics-comfort-gym-gloves': 1599,
    'frido-ultimate-lumbo-sacral-belt': 1599,
    'frido-ultimate-tailbone-pain-relief-seat-cushion': 1593,
    'frido-ultimate-piles-pain-relief-seat-cushion': 1593,
    'frido-ultimate-coccyx-seat-cushion': 1593,
    'frido-ultra-slim-deep-sleep-pillow-1': 1499,
    'frido-premium-car-neck-rest-cushion': 1499,
    'frido-plantar-fasciitis-pain-relief-ortho-insoles': 1499,
    'frido-ultimate-neck-contour-cervical-pillow': 1499,
    'frido-barefoot-sock-shoe-classic': 1499,
    'everyday-insole-combo': 1499,
    'frido-baby-shoes': 1499,
    'frido-crescent-adjustable-pillow': 1499,
    'frido-mattress-protector-bamboo-terry-fabric': 1399,
    'frido-slim-seat-cushion': 1299,
    'frido-knee-pillow': 1199,
    'frido-ultimate-sofa-backrest': 1199,
    'frido-ultimate-car-backrest-cushion': 1199,
    'frido-ultimate-car-wedge-seat-cushion': 1199,
    'frido-ultimate-car-neck-rest-pillow': 1099,
    'frido-car-neck-rest-mini-pillow': 999,
    'frido-ultimate-cozy-pillow': 999,
    'frido-sports-knee-cap': 999,
    'frido-kids-travel-neck-pillow': 999,
    'frido-orthotics-compression-gloves': 999,
    'frido-ortho-memory-foam-pillow': 999,
    'frido-3d-eye-mask': 999,
    'frido-orthotics-posture-corrector-pro': 999,
    'frido-orthotics-posture-corrector': 999,
    'frido-arch-support-insole': 999,
    'frido-cloud-comfort-arch-support-slippers': 949,
    'frido-orthotics-heel-protector': 899,
    'frido-dual-gel-pro-insoles': 899,
    'frido-active-knee-cap-support': 899,
    'frido-mattress-protector': 849,
    'frido-cloud-comfort-slippers': 849,
    'frido-winter-socks': 799,
    'frido-sports-elbow-cap': 799,
    'frido-ultimate-cozy-classic-pillow': 799,
    'frido-wedge-neck-rest-pillow': 799,
    'frido-eye-mask': 699,
    'frido-gel-cloud-insole': 699,
    'frido-gel-max-comfort-insole': 699,
    'frido-orthotics-wrist-support-brace': 699,
    'frido-ball-of-foot': 699,
    'frido-mouse-wrist-support': 699,
    'frido-dual-gel-insoles': 699,
    'frido-orthotics-knee-support-wrap': 699,
    'frido-max-comfort-memory-hi-per-foam-insole': 649,
    'frido-max-comfort-arch-cushion-insoles': 599,
    'frido-wedge-plus-cushion-cover': 599,
    'frido-nasal-strip-pro': 599,
    'frido-orthopedic-heel-pad-pro-insole': 599,
    'frido-five-toe-socks': 599,
    'frido-arch-sports-insoles': 499,
    'frido-kinesiology-tape': 499,
    'frido-nasal-strips': 499,
    'frido-silicone-gel-insole': 499,
    'frido-kids-socks': 399,
    'frido-orthopedic-heel-pad-insole': 399,
    'frido-active-socks-ankle-length': 399,
    'frido-active-socks': 399,
    'frido-ultimate-silver-mask': 399,
    'frido-ultimate-pro-face-mask': 399,
    'frido-orthotics-toe-separator': 399,
    'frido-ball-of-foot-pro': 399,
    'frido-deep-sleep-pillow-cover': 374,
    'frido-ultimate-face-mask': 349,
}

# Pre-compute compact (alphanumeric-only, no 'frido'/'ultimate') keys for matching.
def _slug(s):
    s = str(s or "").lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")

def _compact(sl):
    return _slug(sl).replace("frido", "").replace("ultimate", "").replace("-", "")

_COMPACT = {_compact(h): p for h, p in PRICE_BY_SLUG.items()}


def mrp_for(subcategory, example=""):
    """Return the MSP (used as MRP), or 0 if no confident match."""
    cands = [subcategory, example]
    # 1) exact slug / frido-prefixed
    for c in cands:
        sl = _slug(c)
        if not sl:
            continue
        if sl in PRICE_BY_SLUG:
            return PRICE_BY_SLUG[sl]
        if ("frido-" + sl) in PRICE_BY_SLUG:
            return PRICE_BY_SLUG["frido-" + sl]
    # 2) compact exact (handles ErgoLuxe vs ergo-luxe etc.)
    for c in cands:
        ck = _compact(c)
        if ck and ck in _COMPACT:
            return _COMPACT[ck]
    # 3) compact containment: longest website key fully inside the product key
    best, best_len = 0, 0
    for c in cands:
        ck = _compact(c)
        if len(ck) < 9:
            continue
        for hk, price in _COMPACT.items():
            if len(hk) >= 9 and hk in ck and len(hk) > best_len:
                best_len, best = len(hk), price
    return best
