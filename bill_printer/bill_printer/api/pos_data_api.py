import frappe
from frappe import _
from frappe.utils import flt


# ─────────────────────────────────────────────────────────────────────────────
# COMPANIES
# ─────────────────────────────────────────────────────────────────────────────
@frappe.whitelist(allow_guest=False)
def get_companies():
    """
    Returns all companies in ERPNext.
    """
    companies = frappe.get_all(
        "Company",
        fields=["name", "company_name", "default_currency"],
        order_by="company_name asc"
    )
    return companies


# ─────────────────────────────────────────────────────────────────────────────
# POS PROFILES (per company)
# ─────────────────────────────────────────────────────────────────────────────
@frappe.whitelist(allow_guest=False)
def get_pos_profiles(company=None):
    """
    Returns all ENABLED POS Profiles, optionally filtered by company.
    Each profile includes the linked price list, currency, and letter head.
    """
    filters = {"disabled": 0}
    if company:
        filters["company"] = company

    profiles = frappe.get_all(
        "POS Profile",
        filters=filters,
        fields=["name", "company", "selling_price_list", "currency", "letter_head", "taxes_and_charges"],
        order_by="name asc"
    )
    return profiles


# ─────────────────────────────────────────────────────────────────────────────
# MAIN POS DATA (items + meta) — called at session start (requires internet)
# ─────────────────────────────────────────────────────────────────────────────
@frappe.whitelist(allow_guest=False)
def get_pos_data(pos_profile, company=None):
    """
    Returns all data needed for the offline POS page in one payload:
      - company info (name, address, currency, letterhead image)
      - item_groups / categories with images
      - items with prices from the POS Profile's price list

    Parameters:
        pos_profile (str): The POS Profile name to use.
        company     (str): Optional company override (defaults to the POS profile's company).
    """
    if not pos_profile:
        frappe.throw(_("POS Profile is required."))

    # ── Resolve POS Profile ───────────────────────────────────────────────
    profile = frappe.db.get_value(
        "POS Profile",
        pos_profile,
        ["name", "company", "selling_price_list", "currency", "letter_head", "taxes_and_charges", "disabled"],
        as_dict=True
    )
    if not profile:
        frappe.throw(_("POS Profile '{0}' not found.").format(pos_profile))
    if profile.disabled:
        frappe.throw(_("POS Profile '{0}' is disabled.").format(pos_profile))

    effective_company = company or profile.company
    price_list        = profile.selling_price_list or "Standard Selling"
    currency          = profile.currency or "NGN"

    # ── Company Info ───────────────────────────────────────────────────────
    comp_data = frappe.db.get_value(
        "Company",
        effective_company,
        ["company_name", "default_currency", "phone_no", "email", "website"],
        as_dict=True
    ) or {}

    # Company address
    address_line = ""
    try:
        addr = frappe.db.sql("""
            SELECT addr.address_line1, addr.address_line2, addr.city, addr.state, addr.country
            FROM `tabAddress` addr
            INNER JOIN `tabDynamic Link` dl ON dl.parent = addr.name
            WHERE dl.link_doctype = 'Company' AND dl.link_name = %s
            LIMIT 1
        """, effective_company, as_dict=True)
        if addr:
            parts = [addr[0].address_line1, addr[0].address_line2, addr[0].city, addr[0].state, addr[0].country]
            address_line = ", ".join(p for p in parts if p)
    except Exception:
        pass

    # ── Letterhead Image ────────────────────────────────────────────────────
    letterhead_image = ""
    letterhead_name  = profile.letter_head
    if letterhead_name:
        lh = frappe.db.get_value(
            "Letter Head",
            letterhead_name,
            ["image", "content"],
            as_dict=True
        )
        if lh:
            if lh.image:
                letterhead_image = lh.image
            elif lh.content:
                # Extract first src="..." from HTML content
                import re
                m = re.search(r'src=["\']([^"\']+)["\']', lh.content or "")
                if m:
                    letterhead_image = m.group(1)

    # If no letterhead, try the default one
    if not letterhead_image:
        default_lh = frappe.db.get_value("Letter Head", {"is_default": 1}, ["image", "content"], as_dict=True)
        if default_lh:
            if default_lh.image:
                letterhead_image = default_lh.image
            elif default_lh.content:
                import re
                m = re.search(r'src=["\']([^"\']+)["\']', default_lh.content or "")
                if m:
                    letterhead_image = m.group(1)

    # ── Item Groups / Categories ────────────────────────────────────────────
    item_groups_raw = frappe.get_all(
        "Item Group",
        filters={"is_group": 0},
        fields=["name", "item_group_name", "image"],
        order_by="item_group_name asc"
    )
    item_group_map = {g.name: {"name": g.name, "label": g.item_group_name, "image": g.image or ""} for g in item_groups_raw}

    # ── Items with Prices ───────────────────────────────────────────────────
    items_raw = frappe.get_all(
        "Item",
        filters={"disabled": 0, "is_sales_item": 1},
        fields=["name as item_code", "item_name", "item_group", "description", "image", "stock_uom"],
        order_by="item_name asc",
        limit=10000
    )

    if not items_raw:
        return _build_response(
            comp_data, effective_company, address_line, currency,
            price_list, pos_profile, letterhead_image,
            item_group_map, [], []
        )

    item_codes = [i.item_code for i in items_raw]

    # Prices from Item Price
    price_rows = frappe.get_all(
        "Item Price",
        filters={"price_list": price_list, "selling": 1, "item_code": ["in", item_codes]},
        fields=["item_code", "price_list_rate", "uom"],
        order_by="item_code asc"
    )
    price_map = {}
    for p in price_rows:
        if p.item_code not in price_map:
            price_map[p.item_code] = flt(p.price_list_rate)

    # Build items list
    items = []
    used_groups = set()

    for item in items_raw:
        price = price_map.get(item.item_code, 0.0)
        items.append({
            "item_code":   item.item_code,
            "item_name":   item.item_name,
            "item_group":  item.item_group or "General",
            "description": item.description or "",
            "image":       item.image or "",
            "stock_uom":   item.stock_uom or "Nos",
            "price":       flt(price)
        })
        used_groups.add(item.item_group or "General")

    # Only return groups that actually have items
    categories = []
    for g in item_groups_raw:
        if g.name in used_groups:
            categories.append({
                "name":  g.name,
                "label": g.item_group_name,
                "image": g.image or ""
            })

    return _build_response(
        comp_data, effective_company, address_line, currency,
        price_list, pos_profile, letterhead_image,
        item_group_map, categories, items
    )


def _build_response(comp_data, company_name, address_line, currency,
                    price_list, pos_profile, letterhead_image,
                    item_group_map, categories, items):
    return {
        "company": {
            "name":             comp_data.get("company_name") or company_name,
            "address":          address_line,
            "currency":         currency,
            "phone":            comp_data.get("phone_no") or "",
            "email":            comp_data.get("email") or "",
            "website":          comp_data.get("website") or "",
            "letterhead_image": letterhead_image
        },
        "pos_profile": pos_profile,
        "price_list":  price_list,
        "currency":    currency,
        "categories":  categories,
        "items":       items
    }
