// Menus and main headings in Bangla. English is used for anything not listed.
const bn = {
  "Home": "হোম", "Compare": "তুলনা", "Price Alerts": "দামের অ্যালার্ট", "Saved": "সংরক্ষিত", "More": "আরও",
  "Currency Converter": "মুদ্রা রূপান্তর", "More Stores": "আরও দোকান", "SmartBot": "স্মার্টবট", "Help": "সাহায্য", "About Us": "আমাদের সম্পর্কে",
  "Log in": "লগ ইন", "Log out": "লগ আউট", "Dashboard": "ড্যাশবোর্ড", "Settings": "সেটিংস", "Saved Items": "সংরক্ষিত পণ্য", "Search": "খুঁজুন",
  "Better Prices. Smarter Choices.": "ভালো দাম। বুদ্ধিমান পছন্দ।",
  "Compare prices, check delivery and see the total cost, all in one place.": "দাম তুলনা করুন, ডেলিভারি দেখুন, মোট খরচ জানুন, সব এক জায়গায়।",
  "Popular searches:": "জনপ্রিয় খোঁজ:", "Compare Prices": "দাম তুলনা", "Total Cost": "মোট খরচ", "Currency Conversion": "মুদ্রা রূপান্তর",
  "Trending Deals": "সেরা ছাড়", "View all deals": "সব ছাড় দেখুন", "Compare Products": "পণ্য তুলনা করুন", "Find the best deals side by side.": "পাশাপাশি সেরা দাম দেখুন।",
  "Get notified when your favorite products drop in price.": "পছন্দের পণ্যের দাম কমলে জানতে পারবেন।",
  "Keep track of products you're interested in.": "আগ্রহের পণ্যগুলো এক জায়গায় রাখুন।", "Add Alert": "অ্যালার্ট যোগ করুন", "Create a Price Alert": "দামের অ্যালার্ট তৈরি করুন",
};
export const translate = (language) => (text) => (language === "bn" && bn[text]) || text;
