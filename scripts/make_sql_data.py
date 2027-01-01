"""Make the example databases of the SQL agent: python scripts/make_sql_data.py

Every database exists twice: the same tables, but different rows. The agent works on
"visible". Its answer is also tried on "hidden", which it never sees.
The files are already in verifix/text2sql/data, so you only need this to change them.
"""

import random
from datetime import date, timedelta
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "verifix" / "text2sql" / "data"

SHOP = """CREATE TABLE customers (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    city TEXT NOT NULL,
    email TEXT,  -- NULL if the customer gave none
    signup_date TEXT NOT NULL  -- YYYY-MM-DD
);
CREATE TABLE products (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    price REAL NOT NULL  -- the price today
);
CREATE TABLE orders (
    id INTEGER PRIMARY KEY,
    customer_id INTEGER NOT NULL REFERENCES customers(id),
    order_date TEXT NOT NULL,  -- YYYY-MM-DD
    status TEXT NOT NULL  -- 'delivered', 'open' or 'cancelled'
);
CREATE TABLE order_items (
    order_id INTEGER NOT NULL REFERENCES orders(id),
    product_id INTEGER NOT NULL REFERENCES products(id),
    quantity INTEGER NOT NULL,
    unit_price REAL NOT NULL,  -- the price on the day of the order
    PRIMARY KEY (order_id, product_id)
);
"""
SCHOOL = """CREATE TABLE teachers (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    mentor_id INTEGER REFERENCES teachers(id)  -- NULL if the teacher has no mentor
);
CREATE TABLE students (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    year INTEGER NOT NULL  -- 1, 2 or 3
);
CREATE TABLE courses (
    id INTEGER PRIMARY KEY,
    title TEXT NOT NULL,
    teacher_id INTEGER NOT NULL REFERENCES teachers(id),
    credits INTEGER NOT NULL
);
CREATE TABLE enrollments (
    student_id INTEGER NOT NULL REFERENCES students(id),
    course_id INTEGER NOT NULL REFERENCES courses(id),
    grade INTEGER,  -- 0 to 100, NULL while the course is still running
    PRIMARY KEY (student_id, course_id)
);
"""
PEOPLE = ["Asha Rao", "Ben Carter", "Chloe Martin", "Dev Mehta", "Elif Kaya", "Femi Ade", "Grace Lin", "Hugo Silva",
          "Ines Costa", "Jonas Berg", "Kavya Iyer", "Liam Walsh", "Mira Patel", "Noor Aziz", "Omar Haddad",
          "Priya Nair", "Quinn Doyle", "Rosa Vega", "Sam Okoro", "Tara Singh", "Uma Das", "Victor Hugo",
          "Wen Zhao", "Yara Nasser"]
CITIES = ["Hyderabad", "Chennai", "Mumbai", "Pune", "Delhi"]
PRODUCTS = [("Notebook", "paper"), ("Sketchbook", "paper"), ("Planner", "paper"), ("Gel Pen", "writing"),
            ("Fountain Pen", "writing"), ("Pencil Set", "writing"), ("Highlighter", "writing"),
            ("Desk Lamp", "desk"), ("Pen Holder", "desk"), ("Desk Mat", "desk"), ("Backpack", "bags"),
            ("Laptop Sleeve", "bags"), ("Gift Card", "other"), ("Sticker Pack", "other"),
            ("Eraser", "writing"), ("Tote Bag", "bags"), ("Monitor Stand", "desk"), ("Postcard Set", "paper")]
TEACHERS = ["Dr. Banerjee", "Dr. Cole", "Dr. Fischer", "Dr. Gupta", "Dr. Moreau", "Dr. Novak", "Dr. Reddy"]
COURSES = ["Algebra", "Biology", "Chemistry", "Databases", "Economics", "French", "Geometry", "History",
           "Statistics", "Poetry"]


def day(rng: random.Random, first: date, days: int) -> str:
    return (first + timedelta(days=rng.randrange(days))).isoformat()


def shop(rng: random.Random) -> dict[str, list[tuple]]:
    names, products = PEOPLE[:], PRODUCTS[:]
    rng.shuffle(names)
    rng.shuffle(products)
    # Two customers with the same name, to catch queries that group by the name.
    names = names[:20] + ["Mira Patel"] * (2 - names[:20].count("Mira Patel"))
    customers = [(i, n, rng.choice(CITIES), None if rng.random() < .25 else f"{n.split()[0].lower()}{i}@example.com",
                  day(rng, date(2024, 1, 1), 700)) for i, n in enumerate(names, 1)]
    goods = [(i, n, c, rng.randrange(4, 160) / 2) for i, (n, c) in enumerate(products[:14], 1)]
    buyers = rng.sample([c[0] for c in customers], 17)
    sellers = rng.sample(goods, 12)  # two products were never ordered
    orders, items = [], []
    for i in range(1, 61):
        orders.append((i, rng.choice(buyers), day(rng, date(2025, 1, 1), 365),
                       rng.choices(["delivered", "open", "cancelled"], [6, 2, 2])[0]))
        for p in rng.sample(sellers, rng.choice([1, 1, 2, 3])):
            items.append((i, p[0], rng.randrange(1, 6), max(1.0, p[3] + rng.choice([-1.5, -1, -.5, 0, 0]))))
    return {"customers": customers, "products": goods, "orders": orders, "order_items": items}


def school(rng: random.Random) -> dict[str, list[tuple]]:
    names, staff, titles = PEOPLE[:], TEACHERS[:], COURSES[:]
    for x in (names, staff, titles):
        rng.shuffle(x)
    teachers = [(i, n, None if i <= 2 else rng.randrange(1, i)) for i, n in enumerate(staff, 1)]
    students = [(i, n, rng.randrange(1, 4)) for i, n in enumerate(names, 1)]
    courses = [(i, t, rng.randrange(1, 6), rng.choice([3, 4, 6])) for i, t in enumerate(titles, 1)]
    marks = []
    for s in rng.sample(students, 21):
        for c in rng.sample(courses[:9], rng.randrange(1, 5)):
            marks.append((s[0], c[0], None if rng.random() < .25 else rng.randrange(35, 101)))
    return {"teachers": teachers, "students": students, "courses": courses, "enrollments": sorted(marks)}


def literal(v) -> str:
    return "NULL" if v is None else "'" + v.replace("'", "''") + "'" if isinstance(v, str) else str(v)


def write(name: str, schema: str, make, seeds: dict[str, int]) -> None:
    for copy, seed in seeds.items():
        lines = [schema]
        for table, rows in make(random.Random(seed)).items():
            values = ",\n".join("(" + ", ".join(map(literal, r)) + ")" for r in rows)
            lines.append(f"INSERT INTO {table} VALUES\n{values};\n")
        (DATA / f"{name}_{copy}.sql").write_text("\n".join(lines), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    DATA.mkdir(parents=True, exist_ok=True)
    write("shop", SHOP, shop, {"visible": 4, "hidden": 8})
    write("school", SCHOOL, school, {"visible": 1, "hidden": 2})
