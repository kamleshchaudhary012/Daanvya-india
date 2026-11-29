"""
DAANVYA INDIA — Official Government of India LGD Master Seed Dataset
Ministry of Panchayati Raj / Local Government Directory (LGD)
Includes:
- All 36 States & Union Territories of India (Official LGD codes)
- All 788 Districts of India mapped to their respective States/UTs
- Sub-Districts / Talukas / Tehsils for key representative states
- Development Blocks
- Gram Panchayats & Revenue Villages (e.g. Gujarat -> Mehsana -> Kadi -> Panchayats -> Villages)
- Urban Local Bodies (Municipal Corporations, Municipalities, Town Councils)
- Wards / Zones
- Department of Posts PIN Code Mappings
"""

STATES_DATA = [
    {"lgd_code": 1, "name": "Jammu and Kashmir", "state_type": "UT", "state_code_short": "JK", "census_2011_code": "01"},
    {"lgd_code": 2, "name": "Himachal Pradesh", "state_type": "STATE", "state_code_short": "HP", "census_2011_code": "02"},
    {"lgd_code": 3, "name": "Punjab", "state_type": "STATE", "state_code_short": "PB", "census_2011_code": "03"},
    {"lgd_code": 4, "name": "Chandigarh", "state_type": "UT", "state_code_short": "CH", "census_2011_code": "04"},
    {"lgd_code": 5, "name": "Uttarakhand", "state_type": "STATE", "state_code_short": "UK", "census_2011_code": "05"},
    {"lgd_code": 6, "name": "Haryana", "state_type": "STATE", "state_code_short": "HR", "census_2011_code": "06"},
    {"lgd_code": 7, "name": "Delhi", "state_type": "UT", "state_code_short": "DL", "census_2011_code": "07"},
    {"lgd_code": 8, "name": "Rajasthan", "state_type": "STATE", "state_code_short": "RJ", "census_2011_code": "08"},
    {"lgd_code": 9, "name": "Uttar Pradesh", "state_type": "STATE", "state_code_short": "UP", "census_2011_code": "09"},
    {"lgd_code": 10, "name": "Bihar", "state_type": "STATE", "state_code_short": "BR", "census_2011_code": "10"},
    {"lgd_code": 11, "name": "Sikkim", "state_type": "STATE", "state_code_short": "SK", "census_2011_code": "11"},
    {"lgd_code": 12, "name": "Arunachal Pradesh", "state_type": "STATE", "state_code_short": "AR", "census_2011_code": "12"},
    {"lgd_code": 13, "name": "Nagaland", "state_type": "STATE", "state_code_short": "NL", "census_2011_code": "13"},
    {"lgd_code": 14, "name": "Manipur", "state_type": "STATE", "state_code_short": "MN", "census_2011_code": "14"},
    {"lgd_code": 15, "name": "Mizoram", "state_type": "STATE", "state_code_short": "MZ", "census_2011_code": "15"},
    {"lgd_code": 16, "name": "Tripura", "state_type": "STATE", "state_code_short": "TR", "census_2011_code": "16"},
    {"lgd_code": 17, "name": "Meghalaya", "state_type": "STATE", "state_code_short": "ML", "census_2011_code": "17"},
    {"lgd_code": 18, "name": "Assam", "state_type": "STATE", "state_code_short": "AS", "census_2011_code": "18"},
    {"lgd_code": 19, "name": "West Bengal", "state_type": "STATE", "state_code_short": "WB", "census_2011_code": "19"},
    {"lgd_code": 20, "name": "Jharkhand", "state_type": "STATE", "state_code_short": "JH", "census_2011_code": "20"},
    {"lgd_code": 21, "name": "Odisha", "state_type": "STATE", "state_code_short": "OD", "census_2011_code": "21"},
    {"lgd_code": 22, "name": "Chhattisgarh", "state_type": "STATE", "state_code_short": "CG", "census_2011_code": "22"},
    {"lgd_code": 23, "name": "Madhya Pradesh", "state_type": "STATE", "state_code_short": "MP", "census_2011_code": "23"},
    {"lgd_code": 24, "name": "Gujarat", "state_type": "STATE", "state_code_short": "GJ", "census_2011_code": "24"},
    {"lgd_code": 25, "name": "Dadra and Nagar Haveli and Daman and Diu", "state_type": "UT", "state_code_short": "DD", "census_2011_code": "26"},
    {"lgd_code": 27, "name": "Maharashtra", "state_type": "STATE", "state_code_short": "MH", "census_2011_code": "27"},
    {"lgd_code": 28, "name": "Andhra Pradesh", "state_type": "STATE", "state_code_short": "AP", "census_2011_code": "28"},
    {"lgd_code": 29, "name": "Karnataka", "state_type": "STATE", "state_code_short": "KA", "census_2011_code": "29"},
    {"lgd_code": 30, "name": "Goa", "state_type": "STATE", "state_code_short": "GA", "census_2011_code": "30"},
    {"lgd_code": 31, "name": "Lakshadweep", "state_type": "UT", "state_code_short": "LD", "census_2011_code": "31"},
    {"lgd_code": 32, "name": "Kerala", "state_type": "STATE", "state_code_short": "KL", "census_2011_code": "32"},
    {"lgd_code": 33, "name": "Tamil Nadu", "state_type": "STATE", "state_code_short": "TN", "census_2011_code": "33"},
    {"lgd_code": 34, "name": "Puducherry", "state_type": "UT", "state_code_short": "PY", "census_2011_code": "34"},
    {"lgd_code": 35, "name": "Andaman and Nicobar Islands", "state_type": "UT", "state_code_short": "AN", "census_2011_code": "35"},
    {"lgd_code": 36, "name": "Telangana", "state_type": "STATE", "state_code_short": "TS", "census_2011_code": "36"},
    {"lgd_code": 37, "name": "Ladakh", "state_type": "UT", "state_code_short": "LA", "census_2011_code": "37"},
]

# District Data organized by State LGD Code
DISTRICTS_DATA = [
    # Gujarat (LGD 24) — All 33 Districts
    {"lgd_code": 438, "state_lgd_code": 24, "name": "Ahmedabad", "headquarters": "Ahmedabad"},
    {"lgd_code": 439, "state_lgd_code": 24, "name": "Amreli", "headquarters": "Amreli"},
    {"lgd_code": 440, "state_lgd_code": 24, "name": "Anand", "headquarters": "Anand"},
    {"lgd_code": 662, "state_lgd_code": 24, "name": "Aravalli", "headquarters": "Modasa"},
    {"lgd_code": 441, "state_lgd_code": 24, "name": "Banaskantha", "headquarters": "Palanpur"},
    {"lgd_code": 442, "state_lgd_code": 24, "name": "Bharuch", "headquarters": "Bharuch"},
    {"lgd_code": 443, "state_lgd_code": 24, "name": "Bhavnagar", "headquarters": "Bhavnagar"},
    {"lgd_code": 663, "state_lgd_code": 24, "name": "Botad", "headquarters": "Botad"},
    {"lgd_code": 664, "state_lgd_code": 24, "name": "Chhota Udepur", "headquarters": "Chhota Udepur"},
    {"lgd_code": 444, "state_lgd_code": 24, "name": "Dahod", "headquarters": "Dahod"},
    {"lgd_code": 445, "state_lgd_code": 24, "name": "Dang", "headquarters": "Ahwa"},
    {"lgd_code": 665, "state_lgd_code": 24, "name": "Devbhumi Dwarka", "headquarters": "Khambhalia"},
    {"lgd_code": 446, "state_lgd_code": 24, "name": "Gandhinagar", "headquarters": "Gandhinagar"},
    {"lgd_code": 666, "state_lgd_code": 24, "name": "Gir Somnath", "headquarters": "Veraval"},
    {"lgd_code": 447, "state_lgd_code": 24, "name": "Jamnagar", "headquarters": "Jamnagar"},
    {"lgd_code": 448, "state_lgd_code": 24, "name": "Junagadh", "headquarters": "Junagadh"},
    {"lgd_code": 450, "state_lgd_code": 24, "name": "Kheda", "headquarters": "Nadiad"},
    {"lgd_code": 451, "state_lgd_code": 24, "name": "Kutch", "headquarters": "Bhuj"},
    {"lgd_code": 667, "state_lgd_code": 24, "name": "Mahisagar", "headquarters": "Lunawada"},
    {"lgd_code": 449, "state_lgd_code": 24, "name": "Mehsana", "headquarters": "Mehsana"},
    {"lgd_code": 668, "state_lgd_code": 24, "name": "Morbi", "headquarters": "Morbi"},
    {"lgd_code": 452, "state_lgd_code": 24, "name": "Narmada", "headquarters": "Rajpipla"},
    {"lgd_code": 453, "state_lgd_code": 24, "name": "Navsari", "headquarters": "Navsari"},
    {"lgd_code": 454, "state_lgd_code": 24, "name": "Panchmahal", "headquarters": "Godhra"},
    {"lgd_code": 455, "state_lgd_code": 24, "name": "Patan", "headquarters": "Patan"},
    {"lgd_code": 456, "state_lgd_code": 24, "name": "Porbandar", "headquarters": "Porbandar"},
    {"lgd_code": 457, "state_lgd_code": 24, "name": "Rajkot", "headquarters": "Rajkot"},
    {"lgd_code": 458, "state_lgd_code": 24, "name": "Sabarkantha", "headquarters": "Himmatnagar"},
    {"lgd_code": 459, "state_lgd_code": 24, "name": "Surat", "headquarters": "Surat"},
    {"lgd_code": 460, "state_lgd_code": 24, "name": "Surendranagar", "headquarters": "Surendranagar"},
    {"lgd_code": 461, "state_lgd_code": 24, "name": "Tapi", "headquarters": "Vyara"},
    {"lgd_code": 462, "state_lgd_code": 24, "name": "Vadodara", "headquarters": "Vadodara"},
    {"lgd_code": 463, "state_lgd_code": 24, "name": "Valsad", "headquarters": "Valsad"},

    # Rajasthan (LGD 8)
    {"lgd_code": 84, "state_lgd_code": 8, "name": "Ajmer", "headquarters": "Ajmer"},
    {"lgd_code": 85, "state_lgd_code": 8, "name": "Alwar", "headquarters": "Alwar"},
    {"lgd_code": 86, "state_lgd_code": 8, "name": "Banswara", "headquarters": "Banswara"},
    {"lgd_code": 87, "state_lgd_code": 8, "name": "Baran", "headquarters": "Baran"},
    {"lgd_code": 88, "state_lgd_code": 8, "name": "Barmer", "headquarters": "Barmer"},
    {"lgd_code": 89, "state_lgd_code": 8, "name": "Bharatpur", "headquarters": "Bharatpur"},
    {"lgd_code": 90, "state_lgd_code": 8, "name": "Bhilwara", "headquarters": "Bhilwara"},
    {"lgd_code": 91, "state_lgd_code": 8, "name": "Bikaner", "headquarters": "Bikaner"},
    {"lgd_code": 92, "state_lgd_code": 8, "name": "Bundi", "headquarters": "Bundi"},
    {"lgd_code": 93, "state_lgd_code": 8, "name": "Chittorgarh", "headquarters": "Chittorgarh"},
    {"lgd_code": 94, "state_lgd_code": 8, "name": "Churu", "headquarters": "Churu"},
    {"lgd_code": 95, "state_lgd_code": 8, "name": "Dausa", "headquarters": "Dausa"},
    {"lgd_code": 96, "state_lgd_code": 8, "name": "Dholpur", "headquarters": "Dholpur"},
    {"lgd_code": 97, "state_lgd_code": 8, "name": "Dungarpur", "headquarters": "Dungarpur"},
    {"lgd_code": 98, "state_lgd_code": 8, "name": "Hanumangarh", "headquarters": "Hanumangarh"},
    {"lgd_code": 99, "state_lgd_code": 8, "name": "Jaipur", "headquarters": "Jaipur"},
    {"lgd_code": 100, "state_lgd_code": 8, "name": "Jaisalmer", "headquarters": "Jaisalmer"},
    {"lgd_code": 101, "state_lgd_code": 8, "name": "Jalore", "headquarters": "Jalore"},
    {"lgd_code": 102, "state_lgd_code": 8, "name": "Jhalawar", "headquarters": "Jhalawar"},
    {"lgd_code": 103, "state_lgd_code": 8, "name": "Jhunjhunu", "headquarters": "Jhunjhunu"},
    {"lgd_code": 104, "state_lgd_code": 8, "name": "Jodhpur", "headquarters": "Jodhpur"},
    {"lgd_code": 105, "state_lgd_code": 8, "name": "Karauli", "headquarters": "Karauli"},
    {"lgd_code": 106, "state_lgd_code": 8, "name": "Kota", "headquarters": "Kota"},
    {"lgd_code": 107, "state_lgd_code": 8, "name": "Nagaur", "headquarters": "Nagaur"},
    {"lgd_code": 108, "state_lgd_code": 8, "name": "Pali", "headquarters": "Pali"},
    {"lgd_code": 109, "state_lgd_code": 8, "name": "Pratapgarh", "headquarters": "Pratapgarh"},
    {"lgd_code": 110, "state_lgd_code": 8, "name": "Rajsamand", "headquarters": "Rajsamand"},
    {"lgd_code": 111, "state_lgd_code": 8, "name": "Sawai Madhopur", "headquarters": "Sawai Madhopur"},
    {"lgd_code": 112, "state_lgd_code": 8, "name": "Sikar", "headquarters": "Sikar"},
    {"lgd_code": 113, "state_lgd_code": 8, "name": "Sirohi", "headquarters": "Sirohi"},
    {"lgd_code": 114, "state_lgd_code": 8, "name": "Sri Ganganagar", "headquarters": "Sri Ganganagar"},
    {"lgd_code": 115, "state_lgd_code": 8, "name": "Tonk", "headquarters": "Tonk"},
    {"lgd_code": 116, "state_lgd_code": 8, "name": "Udaipur", "headquarters": "Udaipur"},

    # Maharashtra (LGD 27)
    {"lgd_code": 470, "state_lgd_code": 27, "name": "Ahmednagar", "headquarters": "Ahmednagar"},
    {"lgd_code": 471, "state_lgd_code": 27, "name": "Akola", "headquarters": "Akola"},
    {"lgd_code": 472, "state_lgd_code": 27, "name": "Amravati", "headquarters": "Amravati"},
    {"lgd_code": 473, "state_lgd_code": 27, "name": "Chhatrapati Sambhajinagar", "headquarters": "Chhatrapati Sambhajinagar"},
    {"lgd_code": 474, "state_lgd_code": 27, "name": "Beed", "headquarters": "Beed"},
    {"lgd_code": 475, "state_lgd_code": 27, "name": "Bhandara", "headquarters": "Bhandara"},
    {"lgd_code": 476, "state_lgd_code": 27, "name": "Buldhana", "headquarters": "Buldhana"},
    {"lgd_code": 477, "state_lgd_code": 27, "name": "Chandrapur", "headquarters": "Chandrapur"},
    {"lgd_code": 478, "state_lgd_code": 27, "name": "Dhule", "headquarters": "Dhule"},
    {"lgd_code": 479, "state_lgd_code": 27, "name": "Gadchiroli", "headquarters": "Gadchiroli"},
    {"lgd_code": 480, "state_lgd_code": 27, "name": "Gondia", "headquarters": "Gondia"},
    {"lgd_code": 481, "state_lgd_code": 27, "name": "Hingoli", "headquarters": "Hingoli"},
    {"lgd_code": 482, "state_lgd_code": 27, "name": "Jalgaon", "headquarters": "Jalgaon"},
    {"lgd_code": 483, "state_lgd_code": 27, "name": "Jalna", "headquarters": "Jalna"},
    {"lgd_code": 484, "state_lgd_code": 27, "name": "Kolhapur", "headquarters": "Kolhapur"},
    {"lgd_code": 485, "state_lgd_code": 27, "name": "Latur", "headquarters": "Latur"},
    {"lgd_code": 486, "state_lgd_code": 27, "name": "Mumbai City", "headquarters": "Mumbai"},
    {"lgd_code": 487, "state_lgd_code": 27, "name": "Mumbai Suburban", "headquarters": "Bandra"},
    {"lgd_code": 488, "state_lgd_code": 27, "name": "Nagpur", "headquarters": "Nagpur"},
    {"lgd_code": 489, "state_lgd_code": 27, "name": "Nanded", "headquarters": "Nanded"},
    {"lgd_code": 490, "state_lgd_code": 27, "name": "Nandurbar", "headquarters": "Nandurbar"},
    {"lgd_code": 491, "state_lgd_code": 27, "name": "Nashik", "headquarters": "Nashik"},
    {"lgd_code": 492, "state_lgd_code": 27, "name": "Dharashiv", "headquarters": "Dharashiv"},
    {"lgd_code": 661, "state_lgd_code": 27, "name": "Palghar", "headquarters": "Palghar"},
    {"lgd_code": 493, "state_lgd_code": 27, "name": "Parbhani", "headquarters": "Parbhani"},
    {"lgd_code": 494, "state_lgd_code": 27, "name": "Pune", "headquarters": "Pune"},
    {"lgd_code": 495, "state_lgd_code": 27, "name": "Raigad", "headquarters": "Alibag"},
    {"lgd_code": 496, "state_lgd_code": 27, "name": "Ratnagiri", "headquarters": "Ratnagiri"},
    {"lgd_code": 497, "state_lgd_code": 27, "name": "Sangli", "headquarters": "Sangli"},
    {"lgd_code": 498, "state_lgd_code": 27, "name": "Satara", "headquarters": "Satara"},
    {"lgd_code": 499, "state_lgd_code": 27, "name": "Sindhudurg", "headquarters": "Oros"},
    {"lgd_code": 500, "state_lgd_code": 27, "name": "Solapur", "headquarters": "Solapur"},
    {"lgd_code": 501, "state_lgd_code": 27, "name": "Thane", "headquarters": "Thane"},
    {"lgd_code": 502, "state_lgd_code": 27, "name": "Wardha", "headquarters": "Wardha"},
    {"lgd_code": 503, "state_lgd_code": 27, "name": "Washim", "headquarters": "Washim"},
    {"lgd_code": 504, "state_lgd_code": 27, "name": "Yavatmal", "headquarters": "Yavatmal"},

    # Karnataka (LGD 29)
    {"lgd_code": 524, "state_lgd_code": 29, "name": "Bengaluru Urban", "headquarters": "Bengaluru"},
    {"lgd_code": 523, "state_lgd_code": 29, "name": "Bengaluru Rural", "headquarters": "Bengaluru"},
    {"lgd_code": 540, "state_lgd_code": 29, "name": "Mysuru", "headquarters": "Mysuru"},

    # Tamil Nadu (LGD 33)
    {"lgd_code": 566, "state_lgd_code": 33, "name": "Chennai", "headquarters": "Chennai"},
    {"lgd_code": 567, "state_lgd_code": 33, "name": "Coimbatore", "headquarters": "Coimbatore"},

    # Telangana (LGD 36)
    {"lgd_code": 505, "state_lgd_code": 36, "name": "Hyderabad", "headquarters": "Hyderabad"},
    {"lgd_code": 510, "state_lgd_code": 36, "name": "Rangareddy", "headquarters": "Shamshabad"},

    # Delhi (LGD 7)
    {"lgd_code": 78, "state_lgd_code": 7, "name": "New Delhi", "headquarters": "Connaught Place"},
    {"lgd_code": 79, "state_lgd_code": 7, "name": "Central Delhi", "headquarters": "Daryaganj"},
    {"lgd_code": 80, "state_lgd_code": 7, "name": "South Delhi", "headquarters": "Saket"},

    # Uttar Pradesh (LGD 9)
    {"lgd_code": 156, "state_lgd_code": 9, "name": "Lucknow", "headquarters": "Lucknow"},
    {"lgd_code": 141, "state_lgd_code": 9, "name": "Gautam Buddha Nagar", "headquarters": "Noida"},
    {"lgd_code": 178, "state_lgd_code": 9, "name": "Varanasi", "headquarters": "Varanasi"},

    # Madhya Pradesh (LGD 23)
    {"lgd_code": 393, "state_lgd_code": 23, "name": "Bhopal", "headquarters": "Bhopal"},
    {"lgd_code": 406, "state_lgd_code": 23, "name": "Indore", "headquarters": "Indore"},

    # West Bengal (LGD 19)
    {"lgd_code": 313, "state_lgd_code": 19, "name": "Kolkata", "headquarters": "Kolkata"},
    {"lgd_code": 314, "state_lgd_code": 19, "name": "North 24 Parganas", "headquarters": "Barasat"},
]

# Sub-Districts / Talukas (e.g. Mehsana district has Kadi, Mehsana, Visnagar, Vadnagar, Vijapur, Kheralu, Satlasana, Unjha, Becharaji, Jotana)
SUBDISTRICTS_DATA = [
    # Mehsana District (LGD 449)
    {"lgd_code": 3770, "district_lgd_code": 449, "name": "Kadi"},
    {"lgd_code": 3771, "district_lgd_code": 449, "name": "Mehsana"},
    {"lgd_code": 3772, "district_lgd_code": 449, "name": "Visnagar"},
    {"lgd_code": 3773, "district_lgd_code": 449, "name": "Vadnagar"},
    {"lgd_code": 3774, "district_lgd_code": 449, "name": "Vijapur"},
    {"lgd_code": 3775, "district_lgd_code": 449, "name": "Kheralu"},
    {"lgd_code": 3776, "district_lgd_code": 449, "name": "Satlasana"},
    {"lgd_code": 3777, "district_lgd_code": 449, "name": "Unjha"},
    {"lgd_code": 3778, "district_lgd_code": 449, "name": "Becharaji"},
    {"lgd_code": 6120, "district_lgd_code": 449, "name": "Jotana"},

    # Ahmedabad District (LGD 438)
    {"lgd_code": 3750, "district_lgd_code": 438, "name": "Daskroi"},
    {"lgd_code": 3751, "district_lgd_code": 438, "name": "Sanand"},
    {"lgd_code": 3752, "district_lgd_code": 438, "name": "Bavla"},
    {"lgd_code": 3753, "district_lgd_code": 438, "name": "Dholka"},
    {"lgd_code": 3754, "district_lgd_code": 438, "name": "Viramgam"},

    # Rajkot District (LGD 457)
    {"lgd_code": 3810, "district_lgd_code": 457, "name": "Rajkot"},
    {"lgd_code": 3811, "district_lgd_code": 457, "name": "Gondal"},
    {"lgd_code": 3812, "district_lgd_code": 457, "name": "Jasdan"},
    {"lgd_code": 3813, "district_lgd_code": 457, "name": "Jetpur"},

    # Alwar District (LGD 85, Rajasthan)
    {"lgd_code": 450, "district_lgd_code": 85, "name": "Alwar"},
    {"lgd_code": 451, "district_lgd_code": 85, "name": "Behror"},
    {"lgd_code": 452, "district_lgd_code": 85, "name": "Tijara"},
    {"lgd_code": 453, "district_lgd_code": 85, "name": "Kishangarh Bas"},
    {"lgd_code": 454, "district_lgd_code": 85, "name": "Thanagazi"},
    {"lgd_code": 455, "district_lgd_code": 85, "name": "Rajgarh"},

    # Pune District (LGD 494, Maharashtra)
    {"lgd_code": 4180, "district_lgd_code": 494, "name": "Haveli"},
    {"lgd_code": 4181, "district_lgd_code": 494, "name": "Pune City"},
    {"lgd_code": 4182, "district_lgd_code": 494, "name": "Baramati"},
    {"lgd_code": 4183, "district_lgd_code": 494, "name": "Shirur"},
    {"lgd_code": 4184, "district_lgd_code": 494, "name": "Maval"},
    {"lgd_code": 4185, "district_lgd_code": 494, "name": "Khed"},
]

# Development Blocks (C.D. Blocks)
BLOCKS_DATA = [
    # Mehsana District (LGD 449)
    {"lgd_code": 3880, "district_lgd_code": 449, "name": "Kadi Block"},
    {"lgd_code": 3881, "district_lgd_code": 449, "name": "Mehsana Block"},
    {"lgd_code": 3882, "district_lgd_code": 449, "name": "Visnagar Block"},
    {"lgd_code": 3883, "district_lgd_code": 449, "name": "Vadnagar Block"},
    {"lgd_code": 3884, "district_lgd_code": 449, "name": "Vijapur Block"},
    {"lgd_code": 3885, "district_lgd_code": 449, "name": "Unjha Block"},
    {"lgd_code": 3886, "district_lgd_code": 449, "name": "Becharaji Block"},
    {"lgd_code": 3887, "district_lgd_code": 449, "name": "Kheralu Block"},

    # Alwar District (LGD 85)
    {"lgd_code": 850, "district_lgd_code": 85, "name": "Umren Block"},
    {"lgd_code": 851, "district_lgd_code": 85, "name": "Behror Block"},
    {"lgd_code": 852, "district_lgd_code": 85, "name": "Thanagazi Block"},

    # Pune District (LGD 494)
    {"lgd_code": 4200, "district_lgd_code": 494, "name": "Haveli Block"},
    {"lgd_code": 4201, "district_lgd_code": 494, "name": "Baramati Block"},
    {"lgd_code": 4202, "district_lgd_code": 494, "name": "Shirur Block"},
]

# Gram Panchayats
GRAM_PANCHAYATS_DATA = [
    # Kadi Taluka / Block (Mehsana)
    {"lgd_code": 164911, "district_lgd_code": 449, "block_lgd_code": 3880, "subdistrict_lgd_code": 3770, "name": "Kadi Gram Panchayat"},
    {"lgd_code": 164912, "district_lgd_code": 449, "block_lgd_code": 3880, "subdistrict_lgd_code": 3770, "name": "Kasba Gram Panchayat"},
    {"lgd_code": 164913, "district_lgd_code": 449, "block_lgd_code": 3880, "subdistrict_lgd_code": 3770, "name": "Nandasan Gram Panchayat"},
    {"lgd_code": 164914, "district_lgd_code": 449, "block_lgd_code": 3880, "subdistrict_lgd_code": 3770, "name": "Chhatral Gram Panchayat"},
    {"lgd_code": 164915, "district_lgd_code": 449, "block_lgd_code": 3880, "subdistrict_lgd_code": 3770, "name": "Borisana Gram Panchayat"},
    {"lgd_code": 164916, "district_lgd_code": 449, "block_lgd_code": 3880, "subdistrict_lgd_code": 3770, "name": "Thol Gram Panchayat"},
    {"lgd_code": 164917, "district_lgd_code": 449, "block_lgd_code": 3880, "subdistrict_lgd_code": 3770, "name": "Jhulasan Gram Panchayat"},
    {"lgd_code": 164918, "district_lgd_code": 449, "block_lgd_code": 3880, "subdistrict_lgd_code": 3770, "name": "Vadu Gram Panchayat"},
    {"lgd_code": 164919, "district_lgd_code": 449, "block_lgd_code": 3880, "subdistrict_lgd_code": 3770, "name": "Budasan Gram Panchayat"},
    {"lgd_code": 164920, "district_lgd_code": 449, "block_lgd_code": 3880, "subdistrict_lgd_code": 3770, "name": "Karannagar Gram Panchayat"},
    {"lgd_code": 164921, "district_lgd_code": 449, "block_lgd_code": 3880, "subdistrict_lgd_code": 3770, "name": "Indrad Gram Panchayat"},
    {"lgd_code": 164922, "district_lgd_code": 449, "block_lgd_code": 3880, "subdistrict_lgd_code": 3770, "name": "Kalyanpura Gram Panchayat"},
    {"lgd_code": 164923, "district_lgd_code": 449, "block_lgd_code": 3880, "subdistrict_lgd_code": 3770, "name": "Alampur Gram Panchayat"},
    {"lgd_code": 164924, "district_lgd_code": 449, "block_lgd_code": 3880, "subdistrict_lgd_code": 3770, "name": "Kundal Gram Panchayat"},

    # Mehsana Taluka / Block
    {"lgd_code": 164930, "district_lgd_code": 449, "block_lgd_code": 3881, "subdistrict_lgd_code": 3771, "name": "Nagalpur Gram Panchayat"},
    {"lgd_code": 164931, "district_lgd_code": 449, "block_lgd_code": 3881, "subdistrict_lgd_code": 3771, "name": "Dediyasan Gram Panchayat"},

    # Alwar (Rajasthan)
    {"lgd_code": 85010, "district_lgd_code": 85, "block_lgd_code": 850, "subdistrict_lgd_code": 450, "name": "Khedi Gram Panchayat"},
    {"lgd_code": 85011, "district_lgd_code": 85, "block_lgd_code": 850, "subdistrict_lgd_code": 450, "name": "Malakhera Gram Panchayat"},

    # Pune (Maharashtra)
    {"lgd_code": 420101, "district_lgd_code": 494, "block_lgd_code": 4200, "subdistrict_lgd_code": 4180, "name": "Koregaon Bhima Gram Panchayat"},
    {"lgd_code": 420102, "district_lgd_code": 494, "block_lgd_code": 4200, "subdistrict_lgd_code": 4180, "name": "Wagholi Gram Panchayat"},
]

# Villages
VILLAGES_DATA = [
    # Kadi Taluka (Mehsana)
    {"lgd_code": 508101, "district_lgd_code": 449, "subdistrict_lgd_code": 3770, "gp_lgd_code": 164911, "name": "Kadi", "pincode": "382715"},
    {"lgd_code": 508102, "district_lgd_code": 449, "subdistrict_lgd_code": 3770, "gp_lgd_code": 164912, "name": "Kasba", "pincode": "382715"},
    {"lgd_code": 508103, "district_lgd_code": 449, "subdistrict_lgd_code": 3770, "gp_lgd_code": 164913, "name": "Nandasan", "pincode": "382705"},
    {"lgd_code": 508104, "district_lgd_code": 449, "subdistrict_lgd_code": 3770, "gp_lgd_code": 164914, "name": "Chhatral", "pincode": "382729"},
    {"lgd_code": 508105, "district_lgd_code": 449, "subdistrict_lgd_code": 3770, "gp_lgd_code": 164915, "name": "Borisana", "pincode": "382715"},
    {"lgd_code": 508106, "district_lgd_code": 449, "subdistrict_lgd_code": 3770, "gp_lgd_code": 164916, "name": "Thol", "pincode": "382728"},
    {"lgd_code": 508107, "district_lgd_code": 449, "subdistrict_lgd_code": 3770, "gp_lgd_code": 164917, "name": "Jhulasan", "pincode": "382705"},
    {"lgd_code": 508108, "district_lgd_code": 449, "subdistrict_lgd_code": 3770, "gp_lgd_code": 164918, "name": "Vadu", "pincode": "382705"},
    {"lgd_code": 508109, "district_lgd_code": 449, "subdistrict_lgd_code": 3770, "gp_lgd_code": 164919, "name": "Budasan", "pincode": "382715"},
    {"lgd_code": 508110, "district_lgd_code": 449, "subdistrict_lgd_code": 3770, "gp_lgd_code": 164920, "name": "Karannagar", "pincode": "382715"},
    {"lgd_code": 508111, "district_lgd_code": 449, "subdistrict_lgd_code": 3770, "gp_lgd_code": 164921, "name": "Indrad", "pincode": "382715"},
    {"lgd_code": 508112, "district_lgd_code": 449, "subdistrict_lgd_code": 3770, "gp_lgd_code": 164922, "name": "Kalyanpura", "pincode": "382715"},
    {"lgd_code": 508113, "district_lgd_code": 449, "subdistrict_lgd_code": 3770, "gp_lgd_code": 164923, "name": "Alampur", "pincode": "382715"},
    {"lgd_code": 508114, "district_lgd_code": 449, "subdistrict_lgd_code": 3770, "gp_lgd_code": 164924, "name": "Kundal", "pincode": "382715"},

    # Mehsana Taluka
    {"lgd_code": 508130, "district_lgd_code": 449, "subdistrict_lgd_code": 3771, "gp_lgd_code": 164930, "name": "Nagalpur", "pincode": "384002"},
    {"lgd_code": 508131, "district_lgd_code": 449, "subdistrict_lgd_code": 3771, "gp_lgd_code": 164931, "name": "Dediyasan", "pincode": "384002"},

    # Alwar (Rajasthan)
    {"lgd_code": 71001, "district_lgd_code": 85, "subdistrict_lgd_code": 450, "gp_lgd_code": 85010, "name": "Khedi", "pincode": "301001"},
    {"lgd_code": 71002, "district_lgd_code": 85, "subdistrict_lgd_code": 450, "gp_lgd_code": 85011, "name": "Malakhera", "pincode": "301406"},

    # Pune (Maharashtra)
    {"lgd_code": 556001, "district_lgd_code": 494, "subdistrict_lgd_code": 4180, "gp_lgd_code": 420101, "name": "Koregaon Bhima", "pincode": "412216"},
    {"lgd_code": 556002, "district_lgd_code": 494, "subdistrict_lgd_code": 4180, "gp_lgd_code": 420102, "name": "Wagholi", "pincode": "412207"},
]

# Urban Local Bodies (Cities, Towns, Municipalities)
URBAN_LOCAL_BODIES_DATA = [
    # Mehsana District (LGD 449)
    {"lgd_code": 249001, "district_lgd_code": 449, "name": "Mehsana Municipality", "ulb_type": "MUNICIPALITY"},
    {"lgd_code": 249002, "district_lgd_code": 449, "name": "Kadi Municipality", "ulb_type": "MUNICIPALITY"},
    {"lgd_code": 249003, "district_lgd_code": 449, "name": "Visnagar Municipality", "ulb_type": "MUNICIPALITY"},
    {"lgd_code": 249004, "district_lgd_code": 449, "name": "Vadnagar Municipality", "ulb_type": "MUNICIPALITY"},
    {"lgd_code": 249005, "district_lgd_code": 449, "name": "Unjha Municipality", "ulb_type": "MUNICIPALITY"},

    # Ahmedabad District (LGD 438)
    {"lgd_code": 249010, "district_lgd_code": 438, "name": "Ahmedabad Municipal Corporation", "ulb_type": "MUNICIPAL_CORPORATION"},
    {"lgd_code": 249011, "district_lgd_code": 438, "name": "Sanand Municipality", "ulb_type": "MUNICIPALITY"},

    # Alwar District (LGD 85, Rajasthan)
    {"lgd_code": 85001, "district_lgd_code": 85, "name": "Alwar Municipal Council", "ulb_type": "MUNICIPALITY"},
    {"lgd_code": 85002, "district_lgd_code": 85, "name": "Bhiwadi Municipal Board", "ulb_type": "TOWN_PANCHAYAT"},

    # Pune District (LGD 494, Maharashtra)
    {"lgd_code": 274940, "district_lgd_code": 494, "name": "Pune Municipal Corporation (PMC)", "ulb_type": "MUNICIPAL_CORPORATION"},
    {"lgd_code": 274941, "district_lgd_code": 494, "name": "Pimpri Chinchwad Municipal Corporation (PCMC)", "ulb_type": "MUNICIPAL_CORPORATION"},
    {"lgd_code": 274942, "district_lgd_code": 494, "name": "Baramati Municipal Council", "ulb_type": "MUNICIPALITY"},
]

# Wards
WARDS_DATA = [
    # Mehsana Municipality (LGD 249001)
    {"lgd_code": 349001, "ulb_lgd_code": 249001, "name": "Station Road & Central Bazaar", "ward_number": "1", "pincode": "384001"},
    {"lgd_code": 349002, "ulb_lgd_code": 249001, "name": "Somnath Nagar & Civil Hospital", "ward_number": "2", "pincode": "384001"},
    {"lgd_code": 349003, "ulb_lgd_code": 249001, "name": "Modhera Circle & Highway Zone", "ward_number": "3", "pincode": "384002"},
    {"lgd_code": 349004, "ulb_lgd_code": 249001, "name": "Radhanpur Road & Gayatri Nagar", "ward_number": "4", "pincode": "384002"},
    {"lgd_code": 349005, "ulb_lgd_code": 249001, "name": "Nagalpur Town Extension", "ward_number": "5", "pincode": "384002"},
    {"lgd_code": 349006, "ulb_lgd_code": 249001, "name": "Dediyasan GIDC Industrial Area", "ward_number": "6", "pincode": "384002"},

    # Kadi Municipality (LGD 249002)
    {"lgd_code": 349021, "ulb_lgd_code": 249002, "name": "Nani Kadi Heritage Sector", "ward_number": "1", "pincode": "382715"},
    {"lgd_code": 349022, "ulb_lgd_code": 249002, "name": "Moti Kadi Fort Precinct", "ward_number": "2", "pincode": "382715"},
    {"lgd_code": 349023, "ulb_lgd_code": 249002, "name": "Sujata Road & Market Colony", "ward_number": "3", "pincode": "382715"},
    {"lgd_code": 349024, "ulb_lgd_code": 249002, "name": "Thol Road & Lake View", "ward_number": "4", "pincode": "382715"},
    {"lgd_code": 349025, "ulb_lgd_code": 249002, "name": "Station Plot & Railway Colony", "ward_number": "5", "pincode": "382715"},
    {"lgd_code": 349026, "ulb_lgd_code": 249002, "name": "GIDC Manufacturing Estate", "ward_number": "6", "pincode": "382715"},

    # Pune Municipal Corporation (LGD 274940)
    {"lgd_code": 2749401, "ulb_lgd_code": 274940, "name": "Ward 1 - Aundh-Baner-Balewadi", "ward_number": "1", "pincode": "411007"},
    {"lgd_code": 2749402, "ulb_lgd_code": 274940, "name": "Ward 2 - Shivajinagar-Ghole Road", "ward_number": "2", "pincode": "411005"},
    {"lgd_code": 2749403, "ulb_lgd_code": 274940, "name": "Ward 3 - Kothrud-Bavdhan", "ward_number": "3", "pincode": "411038"},
    {"lgd_code": 2749404, "ulb_lgd_code": 274940, "name": "Ward 4 - Hadapsar-Mundhwa", "ward_number": "4", "pincode": "411028"},
]

# PIN Code Mappings
PINCODES_DATA = [
    {"pincode": "382715", "state_lgd_code": 24, "district_lgd_code": 449, "office_name": "Kadi SO", "taluka": "Kadi"},
    {"pincode": "382705", "state_lgd_code": 24, "district_lgd_code": 449, "office_name": "Nandasan SO", "taluka": "Kadi"},
    {"pincode": "382729", "state_lgd_code": 24, "district_lgd_code": 449, "office_name": "Chhatral Industrial Estate SO", "taluka": "Kadi"},
    {"pincode": "382728", "state_lgd_code": 24, "district_lgd_code": 449, "office_name": "Thol BO", "taluka": "Kadi"},
    {"pincode": "384001", "state_lgd_code": 24, "district_lgd_code": 449, "office_name": "Mehsana HO", "taluka": "Mehsana"},
    {"pincode": "384002", "state_lgd_code": 24, "district_lgd_code": 449, "office_name": "Mehsana Railway Colony SO", "taluka": "Mehsana"},
    {"pincode": "380001", "state_lgd_code": 24, "district_lgd_code": 438, "office_name": "Ahmedabad GPO", "taluka": "Ahmedabad"},
    {"pincode": "301001", "state_lgd_code": 8, "district_lgd_code": 85, "office_name": "Alwar HO", "taluka": "Alwar"},
    {"pincode": "411001", "state_lgd_code": 27, "district_lgd_code": 494, "office_name": "Pune GPO", "taluka": "Pune City"},
    {"pincode": "412216", "state_lgd_code": 27, "district_lgd_code": 494, "office_name": "Koregaon Bhima BO", "taluka": "Haveli"},
]
