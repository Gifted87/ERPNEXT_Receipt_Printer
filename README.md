# Bill Printer 🖨️

A high-speed, offline-capable POS bill printing webpage for ERPNext. It utilizes IndexedDB to cache items, price lists, and company details in the browser, allowing the cashier interface to run extremely fast and offline.

---

## ✨ Key Features

- **Offline-First**: Cache all items, prices, and categories in the browser. Print receipts even with no network connection.
- **Beautiful Thermal Formatting**: Styled to print perfectly on standard 80mm and 58mm thermal printers (with 100% fluid CSS layout).
- **ERPNext Integration**:
  - Pulls enabled **POS Profiles** dynamically.
  - Automatically loads the correct **Price List** linked to the profile.
  - Fetches the company's official **Letterhead** image for receipt headers.
- **Cashier Control Panel**:
  - Add/modify/remove cart quantities instantly.
  - Quick-add items with placeholder gradient background patterns for missing images.
  - Flat **Tax % Override** and custom **Footer Messages** configured locally on the Settings page.
  - Fixed-amount and percentage **Discount** controls.
  - Automatic **Round Off** toggle.

---

## 🛠️ Tech Stack

- **Frontend**: HTML5, Vanilla CSS, Tailwind CSS (Utility classes), Javascript (ES6), Lucide Icons.
- **Local Storage**: IndexedDB (for structured items/metadata cache), `localStorage` (for session settings).
- **Backend**: Python (Frappe Whitelisted APIs).

---

## 🚀 Installation

Install the app on your bench:

```bash
cd /home/erpnext/frappe-bench
bench get-app https://github.com/YOUR_GITHUB_USERNAME/bill_printer.git
bench --site site1.local install-app bill_printer
bench --site site1.local clear-cache
```

---

## 📖 How to Use

1. **Accessing the App**: Navigate to `http://<your-site>/pos`.
2. **Starting a Session**:
   - Ensure you are online.
   - Select your **Company**, **Location / POS Profile**, and enter the **Cashier Name**.
   - Click **Start Session & Load Items** to download and cache the data.
3. **Selling & Printing**:
   - Tap items to add them to the cart.
   - Change quantity or add discounts.
   - Click **Print Bill** to open the styled print preview dialog.
   - Click **Print Now** to trigger the browser print dialog.

---

## 🔒 License

Distributed under the MIT License. See `license.txt` for more information.
