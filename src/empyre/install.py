from bbsengine6 import io, database, util, member


def init(args, **kwargs):
    return True


def access(args, op, **kwargs):
    return member.checkflag(args, "SYSOP", **kwargs)


def buildargs(args, **kwargs):
    return None


def main(args, **kwargs):
    util.heading("install empyre")
    pool = database.getpool(args)
    with pool:
        conn = database.connect(args, pool=pool)
        with conn:
            if database.schemaexists(args, "empyre") is False:
                if database.createschema(args, "empyre") is False:
                    io.echo(" FAIL ", level="error")
                    return False
            # Tables first (the __<name>.sql files), then the views that read them.
            for t in ("__player", "__ship", "__island", "__shop", "__shop_item", "__shop_storage"):
                if database.importsql(args, t) is False:
                    io.echo(" FAIL ", level="error")
                    return False
            for f in ("player", "ship", "island", "shop", "shop_item", "shop_storage"):
                if database.importsql(args, f) is False:
                    io.echo(" FAIL ", level="error")
                    return False
