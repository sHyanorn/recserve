"""shopify.py on small exports of invented orders: which product each line goes to, what is left out and counted, the ID of a
customer, what it refuses, and docs/SHOPS.md's way from the two exports to a gateway's answer."""

import csv
import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess

import build  # first: it limits BLAS to one thread before numpy loads
import own
import sample_shops
import shopify
import split

import pytest

PAGE = (pathlib.Path(__file__).parents[2] / "docs/SHOPS.md").read_text()
SHELF, SECTION = ((pathlib.Path(__file__).parents[2] / "deploy" / f"recserve-shelf.{kind}").read_text() for kind in ("php", "liquid"))
AT = "2026-03-02 08:26:00 -0500"
# The products: title, handle, status, SKU, option, in the online store or not. A later line of a product has its handle, SKU and option alone.
PRODUCTS = [
    ("Dog Bed", "bed", "Active", "BED-S", "S", "true"), ("", "bed", "", "BED-M", "M", ""),
    ("Rope - Long", "rope", "Active", "", "Default Title", ""),
    ("Food", "food", "Active", "F1", "Default Title", "true"),
    ("Food - Beef", "food-beef", "Active", "F2", "Default Title", "true"), ("Food - Beef", "food-beef-1", "Active", "F3", "Default Title", "true"),
    ("Cup Red", "cup-red", "Active", "CUP", "Default Title", "true"), ("Cup Blue", "cup-blue", "Active", "CUP", "Default Title", "true"),
    ("Old Toy", "toy", "Draft", "TOY", "Default Title", "true"), ("Bone", "bone", "Archived", "BONE", "Default Title", "true"),
    ("Sample", "sample", "Active", "SAMPLE", "Default Title", "false"),
    ("Parcel Protection", "parcel", "Active", "PARCEL", "1.95", "true"),
]
HEAD = ("Title", "URL handle", "Status", "SKU", "Option1 value", "Published on online store")


def line(name="#1", sku="BED-S", item="Dog Bed - S", quantity="1", **cells):
    """A line of the orders export, paid by ann unless cells, with _ for a blank, say otherwise."""
    cells = {"Email": "ann@example.com", "Financial Status": "paid", "Created at": AT} | {k.replace("_", " "): v for k, v in cells.items()}
    return {"Name": name, "Lineitem sku": sku, "Lineitem name": item, "Lineitem quantity": quantity} | cells


def later(name, sku="BED-M", item="Dog Bed - M"):
    """A later line of an order, with what the first line has left blank."""
    return line(name, sku, item, Email="", Financial_Status="", Created_at="")


def write(path, head, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(head)
        w.writerows(rows)


@pytest.fixture
def run(tmp_path, monkeypatch, capsys):
    """A run on lines as the customer, the item and the time of each row of orders.csv, the items for sale and the output."""
    def run(lines, *without, products=PRODUCTS, head=HEAD):
        write("orders_export.csv", shopify.ORDER, [[r.get(c, "") for c in shopify.ORDER] for r in lines])
        os.utime("orders_export.csv", (1_000_000_000,) * 2)
        write("products_export.csv", head, products)
        shopify.main(["orders_export.csv", "products_export.csv", "out", *without])
        rows, for_sale = (list(csv.reader(open(f"out/{name}.csv", newline=""))) for name in ("orders", "for-sale"))
        assert (rows[0], for_sale[0]) == (["customer_id", "item_id", "created_at"], ["item_id", "categories"])
        return [tuple(r) for r in rows[1:]], [h for h, _ in for_sale[1:]], capsys.readouterr().out
    monkeypatch.chdir(tmp_path)
    return run


def sha(address):
    return hashlib.sha256(address.encode()).hexdigest()


@pytest.mark.parametrize("sku, item, handle", [
    ("BED-S", "Dog Bed - S", "bed"),
    ("BED-M", "Last Year's Name - M", "bed"),  # a title changed since
    ("F1", "Food - Beef", "food"),  # the SKU goes before the name
    ("BED-OLD", "dog  bed - M", "bed"),  # a SKU changed since
    ("", "Dog Bed - M", "bed"),  # no SKU
    ("BED-XL", "Dog Bed - XL", "bed"),  # a variant no longer sold
    ("", "Dog Bed - XL", None),  # which without a SKU nothing shows
    ("", "Rope - Long", "rope"),
    ("ROPE-9", "Rope - Long - 9 m", "rope"),
    ("F9", "Food - Beef - 5 kg", None),  # the title of two products, whose first word is a third one's
    ("CUP", "Cup Blue", "cup-blue"),  # a SKU of two products
    ("CUP", "Cup Green", None),
    ("CUP", "Rope - Long - Red", None),  # which the title of one product does not decide, as the products export has the SKU
    ("X", "Nobody Knows", None),
])
def test_the_product_of_a_line(run, sku, item, handle):
    rows, _, out = run([line("#1"), line("#2", sku, item)])
    assert [i for _, i, _ in rows] == ["bed", handle or {"": "no product"}.get(sku, f"no product: {item.rpartition(' - ')[0] or item}")]
    assert (f"not for sale: 1 rows of 1 names that no product of products_export.csv has, or several have, as {item!r} (1)" in out) == (handle is None)


@pytest.mark.parametrize("cells, why", [
    ({"Financial_Status": "refunded"}, "of orders refunded, voided, expired or cancelled"),
    ({"Financial_Status": "voided"}, "of orders refunded, voided, expired or cancelled"),
    ({"Financial_Status": "expired"}, "of orders refunded, voided, expired or cancelled"),
    ({"Cancelled_at": AT}, "of orders refunded, voided, expired or cancelled"),
    ({"Payment_Method": "bogus"}, "of test orders"),
    ({"Payment_Method": "Test payment gateway + Gift Card"}, "of test orders"),
    ({"Email": ""}, "of orders without an e-mail address, as at a till"),
    ({"Financial_Status": "pending"}, "of orders not paid yet, which count once they are paid or you mark them as paid"),
    ({"Financial_Status": "Pending"}, "of orders not paid yet, which count once they are paid or you mark them as paid"),
    ({"Financial_Status": "pending", "Cancelled_at": AT}, "of orders refunded, voided, expired or cancelled"),  # which no payment brings back
    ({"Financial_Status": "pending", "Email": ""}, "of orders without an e-mail address, as at a till"),
    ({"Financial_Status": "on_ice"}, "of orders whose Financial Status, 'on_ice', this command does not know"),
    ({"Financial_Status": ""}, "of orders whose Financial Status, '', this command does not know"),
])
def test_orders_that_are_no_purchase(run, cells, why):
    """Every line of such an order is left out, the later one too, which shows nothing of it."""
    rows, _, out = run([line("#1", **cells), later("#1"), line("#2"), later("#2")])
    assert [i for _, i, _ in rows] == ["bed", "bed"]
    assert re.findall("left out: .*", out) == [f"left out: 2 rows {why}"]


@pytest.mark.parametrize("quantity", ["0", "-1", ""])
def test_a_quantity_that_is_no_purchase(run, quantity):
    rows, _, out = run([line(), line("#1", "F1", "Food", quantity)])
    assert [i for _, i, _ in rows] == ["bed"]
    assert re.findall("left out: .*", out) == ["left out: 1 rows whose quantity is not above 0"]


@pytest.mark.parametrize("status", ["paid", "Paid", "partially_paid", "authorized", "partially_refunded"])
def test_orders_that_are_purchases(run, status):
    """An order whose money is held or taken in part is one, and both lines of one refunded in part, which is said."""
    rows, _, out = run([line(Financial_Status=status), later("#1")])
    assert rows == [(sha("ann@example.com"), "bed", AT)] * 2 and "left out" not in out
    assert ("note: 2 rows are of 1 orders refunded in part" in out) == (status == "partially_refunded")


def test_later_lines_with_and_without_the_order_s_cells(run, tmp_path):
    """Both forms of the export give the same rows: the address and the time of the order's first line."""
    first, second = line("#7", Email="bob@example.com"), later("#7", "F1", "Food")
    blank, *_ = run([first, second])
    for name in ("orders", "for-sale"):
        (tmp_path / f"out/{name}.csv").unlink()
    full, *_ = run([first, second | {"Email": "bob@example.com", "Financial Status": "paid", "Created at": AT}])
    assert blank == full == [(sha("bob@example.com"), "bed", AT), (sha("bob@example.com"), "food", AT)]


def test_a_customer_is_one_person_and_their_address_in_no_file(run, tmp_path):
    rows, _, out = run([line("#1"), line("#2", Email=" Ann@Example.COM "), line("#3", Email="bob@example.com")])
    assert [who for who, _, _ in rows] == [sha("ann@example.com")] * 2 + [sha("bob@example.com")]
    assert "of 2 customers" in out and "@" not in out + (tmp_path / "out/orders.csv").read_text()


def test_the_orders_have_the_time_of_their_export(run):
    """By which the split tells an old export from one that broke off (D391)."""
    run([line()])
    assert os.path.getmtime("out/orders.csv") == 1_000_000_000


def test_the_page_s_ways_to_a_customer_s_id():
    """The ways that docs/SHOPS.md gives lead to the ID that shopify.py gives, for an address with capitals and blanks around it
    too: its command, run as it stands, and its functions for WooCommerce, those of deploy/recserve-shelf.php as well, each by one
    of the same name here."""
    address, step = " Jane2001@Example.com ", {"trim": str.strip, "strtolower": str.lower, "sha256": sha}
    command = re.search(r"^(printf .*) > id$", PAGE, re.M)[1].replace("'jane2001@example.com'", f"'{address}'")
    assert address in command
    assert subprocess.run(["sh", "-c", command], capture_output=True, text=True, check=True).stdout.strip() == shopify.customer(address)
    ways = [re.findall(r"\w+", way)[::-1] for way in re.findall(r"hash\('(.*?)\((?:\$a|\$order)", PAGE + SHELF)]
    assert len(ways) == 3
    for way in ways:
        got = address
        for name in way:
            got = step[name](got)
        assert got == shopify.customer(address) == shopify.customer("jane2001@example.com"), way


@pytest.mark.skipif(not shutil.which("php"), reason="needs php")
@pytest.mark.parametrize("method, steps", [
    ("stripe", {"processing": (1, True), "completed": (1, True)}), ("bacs", {"on-hold": (0, False), "processing": (1, True), "completed": (1, True)}),
    ("cod", {"processing": (0, False), "completed": (1, True)}), ("cod", {"processing": (0, False), "cancelled": (0, False)}),
    ("cod", {"on-hold": (0, False), "completed": (1, True)})])
def test_an_order_of_woocommerce_counts_once_it_is_paid(tmp_path, method, steps):
    """After each step of an order: how often deploy/recserve-shelf.php has sent it, and whether the export has it by docs/SHOPS.md's line. Both have it from the
    same step on, with cash on delivery from Completed on, by stand-ins for WordPress and WooCommerce."""
    (tmp_path / "plugin.php").write_text(SHELF)
    (tmp_path / "walk.php").write_text("""<?php
define('ABSPATH', 1);
function add_action($name, $does) { $GLOBALS['hooks'][$name] = $does; }
function add_filter($name, $does) { $GLOBALS['hooks'][$name] = $does; }
function add_shortcode() {}
function wc_get_is_paid_statuses() { return ['processing', 'completed']; }
function wp_json_encode($what) { return json_encode($what); }
function wp_remote_post() { $GLOBALS['sent']++; return []; }
function wp_remote_retrieve_body() { return '{}'; }
function is_wp_error() { return false; }
function wc_get_order() { return $GLOBALS['order']; }
class WC_Order extends DateTime {
	public $status = 'pending';
	function get_payment_method() { return $GLOBALS['argv'][1]; }
	function has_status($status) { return $this->status === $status; }
	function get_billing_email() { return 'jane@example.com'; }
	function get_date_created() { return $this; }
	function get_items() { return []; }
}
$sent = 0;
$order = new WC_Order();
require 'plugin.php';
""" + re.search(r"add_filter\('woe_order_export_started'.*", PAGE)[0] + """
foreach (array_slice($argv, 2) as $to) {
	$from = $order->status;
	$order->status = $to;
	$hooks['woocommerce_order_status_changed'](7, $from, $to, $order);
	$got[$to] = [$sent, in_array($to, wc_get_is_paid_statuses(), true) && $hooks['woe_order_export_started'](7) === 7];
}
$order = new DateTime(); // a refund, which the export can have too, is no WC_Order and has no way of payment
$got['refund'] = [0, $hooks['woe_order_export_started'](7) === 7];
echo json_encode($got);
""")
    said = subprocess.run(["php", "walk.php", method, *steps], cwd=tmp_path, capture_output=True, text=True, check=True).stdout
    assert {to: tuple(got) for to, got in json.loads(said).items()} == steps | {"refund": (0, True)}


def test_an_id_without_php_is_the_plugin_s(tmp_path):
    """A shop that may not enter PHP makes the IDs by docs/SHOPS.md's lines, of an export with a byte order mark as the plugin for it writes. A guest without an address has none."""
    (tmp_path / "orders.csv").write_text("customer_id,item_id\n Jane2001@Example.com ,7\n,8\n", encoding="utf-8-sig")
    lines = re.search(r"\n  (python3 -c '\n.*?> ids\.csv) && ", PAGE, re.DOTALL)[1]
    subprocess.run(["bash", "-c", re.sub("(?m)^  ", "", lines)], cwd=tmp_path, check=True)
    assert (tmp_path / "ids.csv").read_text().split() == ["customer_id,item_id", f"{shopify.customer('jane2001@example.com')},7", ",8"]


def test_the_section_knows_the_orders_that_count_in_the_export():
    """Those that are paid are signed, and the one whose money is held alone waits beside those that nobody has paid (D412, D452)."""
    paid, waits = ({*re.search(rf"assign {name} = '(.*?)'", SECTION)[1].split(",")} for name in ("paid", "waits"))
    assert waits == {"authorized", shopify.UNPAID} and paid | {"authorized"} == shopify.BOUGHT


@pytest.mark.parametrize("lost, sku, day, refused", [
    (2, "GONE", "2026-03-01", True), (1, "GONE", "2026-03-01", False),  # a fifth of ten names is 2
    (30, "", "2026-03-01", False),  # items written into an order by hand
    (3, "GONE", "2026-01-02", False),  # sold more than 30 days before the last order
])
def test_a_list_of_products_that_is_only_a_part(run, tmp_path, lost, sku, day, refused):
    """Ten names with a SKU sold in the last 30 days, or seven and older ones. A few that lack a product are named in the last line."""
    products = [(f"Thing {n}", f"thing-{n}", "Active", f"T{n}", "Default Title", "") for n in range(10)]
    lines = [line(f"#{n}", f"T{n}", f"Thing {n}") for n in range(10 - lost * (lost < 10))]
    lines += [line(f"#{50 + n}", sku and f"{sku}{n}", f"Gone {n}", Created_at=f"{day} 08:26:00 -0500") for n in range(lost)]
    if refused:
        with pytest.raises(SystemExit) as e:
            run(lines, products=products)
        assert re.match("products_export.csv has no product for 2 of the 10 names with a SKU that sold in the last 30 days", str(e.value))
        assert str(e.value).endswith("If the shop has deleted them, add --whole-list, here and to the split or weekly.sh")
        assert not (tmp_path / "out").exists()
    rows, for_sale, out = run(lines, *["--whole-list"] * refused, products=products)
    assert out.splitlines()[-1].startswith(f"not for sale: {lost} rows of {lost} names that no product of products_export.csv has")
    assert [i for _, i, _ in rows][-lost:] == [f"no product: Gone {n}" if sku else "no product" for n in range(lost)] and for_sale == [f"thing-{n}" for n in range(10)]


def test_a_few_names_decide_nothing(run):
    """Nine names with a SKU, eight of them without a product, are too few to say that the list is only a part."""
    rows, *_ = run([line()] + [line(f"#{2 + n}", f"GONE{n}", f"Gone {n}") for n in range(8)])
    assert [i for _, i, _ in rows] == ["bed", *(f"no product: Gone {n}" for n in range(8))]


def test_what_is_for_sale(run):
    """An active product that the online store shows, and neither a draft, an archived one nor one of --without. Their rows stay, and are not among
    the ten: a week without them would look as if it lacked orders."""
    lines = [line(), line("#2", "PARCEL", "Parcel Protection - 1.95"), line("#3", "TOY", "Old Toy")]
    rows, for_sale, out = run(lines, "--without", "parcel", "cup-red")
    assert for_sale == ["bed", "rope", "food", "food-beef", "food-beef-1", "cup-blue"]
    assert [i for _, i, _ in rows] == ["bed", "parcel", "toy"] and "left out" not in out and "Parcel" not in out


def test_a_product_s_categories(run, tmp_path):
    """Its type and its tags, from its first line, as split.py reads them: a comma parts tags, and is part of a type."""
    products = [("Dog Bed", "bed", "Active", "BED-S", "S", "", "Beds, Baskets", "sale, dogs"), ("", "bed", "", "BED-M", "M", "", "", ""),
                ("Rope", "rope", "Active", "", "", "", "", "dogs"), ("Food", "food", "Active", "", "", "", "Food", ""), ("Cup", "cup", "Active", "", "", "", "", "")]
    run([line()], products=products, head=(*HEAD, "Type", "Tags"))
    got = {r["item_id"]: split.categories_of(r["categories"]) for r in csv.DictReader(open(tmp_path / "out/for-sale.csv", newline=""))}
    assert got == {"bed": {"Beds, Baskets", "sale", "dogs"}, "rope": {"dogs"}, "food": {"Food"}, "cup": set()}


def test_an_older_products_export(run):
    """The columns under their older names give the same."""
    rows, for_sale, _ = run([line(), later("#1")], head=("Title", "Handle", "Status", "Variant SKU", "Option1 Value", "Published"))
    assert [i for _, i, _ in rows] == ["bed", "bed"] and "sample" not in for_sale and "bed" in for_sale


def test_an_export_that_does_not_say_what_the_online_store_shows(run):
    """Then a product that it does not show is for sale, and a line says so."""
    for head, products in ((HEAD, PRODUCTS), (HEAD[:-1], [r[:-1] for r in PRODUCTS])):
        _, for_sale, out = run([line()], head=head, products=products)
        assert ("sample" in for_sale) == ("warning: products_export.csv has no column 'Published on online store', so each active product counts as for sale" in out) == (len(head) < len(HEAD))
        shutil.rmtree("out")


def test_a_product_with_three_options(run):
    products = [("Coat", "coat", "Active", "", "S", "Red", "Wool"), ("Coat", "other-coat", "Active", "", "S", "Red", "Silk")]
    rows, *_ = run([line(sku="", item="Coat - S / Red / Silk")], products=products,
                   head=("Title", "URL handle", "Status", "SKU", "Option1 value", "Option2 value", "Option3 value"))
    assert [i for _, i, _ in rows] == ["other-coat"]


def test_the_ten_products_most_customers_bought(run):
    """By customers, with titles: 12 customers have the insurance, and one has 20 beds."""
    products = [(f"Thing {n}", f"thing-{n}", "Active", f"T{n}", "Default Title", "") for n in range(12)] + PRODUCTS
    lines = [line(f"#{n}", "PARCEL", "Parcel Protection - 1.95", Email=f"c{n}@example.com") for n in range(12)]
    lines += [line(f"#{20 + n}") for n in range(20)]
    lines += [line(f"#{50 + n}{who}", f"T{n}", f"Thing {n}", Email=f"{who}@example.com") for n in range(12) for who in "ab"]
    out = run(lines, products=products)[2]
    shown = out.split("by handle:\n")[1].splitlines()
    assert shown[0].split() == ["12", "parcel", "Parcel", "Protection"]
    assert [r.split()[1] for r in shown[1:10]] == [f"thing-{n}" for n in range(9)]
    assert "--without HANDLE, this time and each week" in shown[10] and "bed" not in "".join(shown[:10])


@pytest.mark.parametrize("orders, products, args, msg", [
    ([], None, [], "orders_export.csv is not what the page Orders of Shopify's admin exports: it has no column 'Email', 'Financial Status'"),
    (None, [["Name", "Amount"]], [], "products_export.csv is not what the page Products of Shopify's admin exports: it has no column 'URL handle', 'Title'"),
    ([line(Created_at="3/2/2026 8:26")], None, [], "orders_export.csv line 2: order #1 was created at '3/2/2026 8:26'; want a time as 2026-03-02 08:26:00 -0500"),
    ([line(), line("#2", "4.00638E+12")], None, [], "orders_export.csv line 3: the SKU, 'Lineitem sku', is '4.00638E+12', a number that a spreadsheet has rounded"),
    (None, [HEAD, ("Dog Bed", "bed", "Active", "4,00638E+12", "S", "")], [], "products_export.csv line 2: the SKU, 'SKU', is '4,00638E+12', a number"),
    ([line()], None, ["--without", "parcels"], "--without parcels: products_export.csv has no such handle"),
    ([line(Financial_Status="voided")], None, [], "no purchase of a product in products_export.csv is left"),
    ([line(item="Gone", sku="GONE")], None, [], "no purchase of a product in products_export.csv is left"),
])
def test_refuses_and_writes_nothing(run, tmp_path, orders, products, args, msg):
    if orders == []:
        write("orders_export.csv", ["Name", "Amount"], [])
        write("products_export.csv", HEAD, PRODUCTS)
        with pytest.raises(SystemExit) as e:
            shopify.main(["orders_export.csv", "products_export.csv", "out"])
    else:
        with pytest.raises(SystemExit) as e:
            run(orders or [line()], *args, head=products[0] if products else HEAD, products=products[1:] if products else PRODUCTS)
    assert msg in str(e.value) and not (tmp_path / "out").exists()


@pytest.mark.parametrize("name", ["orders.csv", "for-sale.csv"])
def test_never_overwrites(run, tmp_path, name):
    (tmp_path / "out").mkdir()
    (tmp_path / "out" / name).write_text("mine")
    with pytest.raises(SystemExit, match=f"out/{name} exists"):
        run([line()])
    assert [(f.name, f.read_text()) for f in (tmp_path / "out").iterdir()] == [(name, "mine")]


def test_the_page_s_output_and_commands(tmp_path, monkeypatch, capsys):
    """The page shows what the converter says of the made-up shop, and then the build that the split prints in the image. Its compose.yaml and
    .env give the gateway the flags, the files and the ports of the docker run that the split prints."""
    images = "ghcr.io/shyanorn/recserve-*:" + re.search(r"recserve-bundle:(\S+) shopify", PAGE)[1]
    build_it, serve = split.commands("day1", "Shop", images).split("\n", 1)
    assert build_it + "\n" in PAGE
    compose = re.search(r"\n```yaml\n(.*?)```\n", PAGE, re.S)[1]
    for name, value in re.findall(r'^echo "(\w+)=(.*?)" >+ \.env$', PAGE, re.M):
        compose = compose.replace(f"${{{name}}}", value)
    image, *flags = re.search(r"(\S+recserve-gateway:\S+) \\\n(.*)", serve, re.S).groups()
    assert f"image: {image}\n" in compose
    assert re.findall(r'"(-[\w-]+)=(.*?)"', compose) == re.findall(r"(-[\w-]+) (\S+)", flags[0])
    assert re.findall(r'"(127\S+)"', compose) == re.findall(r"-p (\S+)", serve) and '".:/data:ro"' in compose and '"$PWD:/data:ro"' in serve
    sample_shops.write_shopify(tmp_path)
    monkeypatch.chdir(tmp_path)
    shopify.main(["orders_export.csv", "products_export.csv", "day1"])
    assert f"\n```\n{capsys.readouterr().out}```\n" in PAGE
    assert set(re.findall(r"ghcr\.io/shyanorn/recserve-\w+:(\S+)", PAGE)) == {images.split(":")[1], "${TAG}"}


@pytest.mark.skipif(not (own.HERE / "../../bin/gateway").exists() and not os.environ.get("RECSERVE_REQUIRE_GATEWAY"), reason="needs make build")
def test_from_the_exports_to_an_answer(tmp_path, monkeypatch, capsys):
    """Converter, split, build and a gateway: customer 1042, whose one order is the newest, is known by the ID of their address
    and gets ten handles of the shop, without what they bought and without the insurance; a stranger is not known."""
    sample_shops.write_shopify(tmp_path)
    monkeypatch.chdir(tmp_path)
    shopify.main(["orders_export.csv", "products_export.csv", ".", "--without", "parcel-protection"])
    split.main(["orders.csv", str(tmp_path), "--for-sale", "for-sale.csv"])
    build.main(str(tmp_path), str(tmp_path / "bundle"), "onnx", True, "Shop", stream_days=14, recency=True, retention_days=365)
    (bundle,) = (tmp_path / "bundle").iterdir()
    known = {}
    with own.gateway(tmp_path, bundle.name, own.preloads(tmp_path)) as c:
        for address in ("Jane1042@Example.com", "nobody@example.com"):
            c.request("POST", "/v1/recommend", json.dumps({"user_id": shopify.customer(address), "k": 10}))
            answer = json.loads(c.getresponse().read())
            items = {i["id"] for i in answer["items"]}
            assert len(items) == 10 and items <= {f"thing-{t:02d}" for t in range(31)} and answer["degraded"] == []
            known[address] = answer["coverage"] is not None, items & {"thing-07", "thing-12"}
            for category, things in (("Toys", range(0, 30, 2)), ("sale", range(0, 30, 5))):
                c.request("POST", "/v1/recommend", json.dumps({"user_id": shopify.customer(address), "k": 100, "category": category}))
                of_it = json.loads(c.getresponse().read())
                had = {"thing-07", "thing-12"} if address.startswith("Jane") else set()
                assert {i["id"] for i in of_it["items"]} == {f"thing-{t:02d}" for t in things} - had and (of_it["coverage"] is None) == (answer["coverage"] is None)
    assert known["Jane1042@Example.com"] == (True, set()) and not known["nobody@example.com"][0]
    assert not any(b"example.com" in f.read_bytes() for f in tmp_path.rglob("*") if f.is_file() and f.name != "orders_export.csv")
