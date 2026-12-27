"""wos: WarehouseOS from the terminal."""
import argparse
import getpass
import sys

import httpx

from wos import api
from wos.channels import CHANNELS, plan


def table(rows: list[list], headers: list[str]) -> None:
    if not rows:
        print("Nothing to show.")
        return
    cells = [headers] + [[str(c) for c in r] for r in rows]
    widths = [max(len(r[i]) for r in cells) for i in range(len(headers))]
    for row in cells:
        print("  ".join(c.ljust(w) for c, w in zip(row, widths)))


def cmd_login(args):
    password = getpass.getpass("Password: ")
    print("Signed in to", api.login(args.url, args.email, password))


def cmd_stock(args):
    wh = api.Warehouse()
    products = {p["id"]: p for p in wh.products()}
    names = {w["id"]: w["code"] for w in wh.warehouses()}
    rows = []
    for r in wh.get("/inventory/"):
        product = products.get(r["product_id"])
        low = float(r["quantity"]) <= float(r["minimum_stock"])
        if product and product["is_active"] and (low or not args.low):
            rows.append([product["sku"], product["title"][:40], names.get(r["warehouse_id"], "?"),
                         f"{float(r['quantity']):g}", f"{float(r['minimum_stock']):g}",
                         "LOW" if low else ""])
    table(rows, ["SKU", "Title", "Warehouse", "Qty", "Min", ""])


def cmd_move(args):
    wh = api.Warehouse()
    product = wh.product_by_sku(args.sku)
    warehouse = wh.warehouse_by_code(args.warehouse)
    movement = wh.post(f"/inventory/warehouses/{warehouse['id']}/{args.command}",
                       {"product_id": product["id"], "quantity": args.quantity,
                        "reference_type": "cli"})
    print(f"{args.sku}: {float(movement['quantity_before']):g} -> "
          f"{float(movement['quantity_after']):g}")


def cmd_minimum(args):
    wh = api.Warehouse()
    product = wh.product_by_sku(args.sku)
    warehouse = wh.warehouse_by_code(args.warehouse)
    rows = wh.get("/inventory/", warehouse_id=warehouse["id"], product_id=product["id"])
    if not rows:
        raise api.CliError("Receive stock for this product first.")
    wh.patch(f"/inventory/{rows[0]['id']}", {"minimum_stock": args.quantity})
    print(f"Minimum for {args.sku} in {args.warehouse} is now {args.quantity:g}")


def cmd_ask(args):
    answer = api.Warehouse().post("/assistant/chat", {"question": " ".join(args.question)})
    print(answer["answer"])


def cmd_woo_sync(args):
    wh = api.Warehouse()
    connections = [c for c in wh.get("/woocommerce/connections") if c["is_active"]]
    if not connections:
        raise api.CliError("Connect your WordPress store in the web app (Integrations) first.")
    for c in connections:
        s = wh.post(f"/woocommerce/connections/{c['id']}/sync")
        print(f"{c['store_url']}: {s['created']} created, {s['updated']} updated, "
              f"{s['skipped']} skipped")


def cmd_push(args):
    stock = api.Warehouse().stock_by_sku(args.warehouse)
    channel = CHANNELS[args.channel]()
    changes = plan(stock, channel.listings())
    table([[i.sku, i.stock, q] for i, q in changes], ["SKU", "On " + args.channel, "New"])
    if not changes:
        return
    if not args.apply:
        print(f"\nPreview only. Record that marketplace's sales first, then add --apply "
              f"to update {len(changes)} item(s).")
        return
    failed = 0
    for item, quantity in changes:
        try:
            channel.set_stock(item, quantity)
        except (httpx.HTTPError, api.CliError) as exc:
            failed += 1
            print(f"FAILED {item.sku}: {exc}", file=sys.stderr)
    print(f"Updated {len(changes) - failed}, failed {failed}.")
    if failed:
        sys.exit(1)


def positive(text: str) -> float:
    value = float(text)
    if not 0 < value < 1e11:
        raise argparse.ArgumentTypeError("must be a positive number")
    return value


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="wos", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("login", help="sign in")
    p.add_argument("email")
    p.add_argument("--url", default="http://127.0.0.1:8000")
    p.set_defaults(func=cmd_login)

    for name, low in (("stock", False), ("low", True)):
        p = sub.add_parser(name, help="low stock only" if low else "all stock")
        p.set_defaults(func=cmd_stock, low=low)

    for name, text in (("receive", "add stock"), ("issue", "remove sold stock")):
        p = sub.add_parser(name, help=text)
        p.add_argument("sku")
        p.add_argument("quantity", type=positive)
        p.add_argument("-w", "--warehouse", required=True, help="warehouse code")
        p.set_defaults(func=cmd_move)

    p = sub.add_parser("minimum", help="set the low-stock threshold")
    p.add_argument("sku")
    p.add_argument("quantity", type=positive)
    p.add_argument("-w", "--warehouse", required=True)
    p.set_defaults(func=cmd_minimum)

    p = sub.add_parser("ask", help="ask the assistant")
    p.add_argument("question", nargs="+")
    p.set_defaults(func=cmd_ask)

    p = sub.add_parser("woo-sync", help="import products from your WordPress store")
    p.set_defaults(func=cmd_woo_sync)

    p = sub.add_parser("push", help="send stock to a marketplace (preview by default)")
    p.add_argument("channel", choices=sorted(CHANNELS))
    p.add_argument("-w", "--warehouse", required=True)
    p.add_argument("--apply", action="store_true", help="really write the changes")
    p.set_defaults(func=cmd_push)
    return parser


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)
    try:
        args.func(args)
    except (api.CliError, httpx.HTTPError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
