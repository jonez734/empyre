"""The news channel migration renames empyre:global to empyre:news in place, once, and keeps history on the feed."""

import re
from pathlib import Path

SQL = Path(__file__).resolve().parents[1] / "empyre" / "sql" / "migrate_news_channel.sql"


def test_the_migration_file_exists():
    assert SQL.exists()


def test_it_renames_the_channel_only_when_the_new_name_is_free():
    text = SQL.read_text(encoding="utf-8")
    assert "set name = 'empyre:news' where name = 'empyre:global'" in text
    assert "name = 'empyre:news')" in text  # guarded: no second empyre:news channel


def test_it_updates_messages_and_the_message_type():
    text = SQL.read_text(encoding="utf-8")
    assert "update engine.__message set channel = 'empyre:news' where channel = 'empyre:global'" in text
    assert "update engine.__message_type set type_name = 'empyre:news' where type_name = 'empyre:global'" in text


def test_it_never_touches_subscriptions_or_mutes():
    text = SQL.read_text(encoding="utf-8")
    assert "__channel_subscriber" not in re.sub(r"--.*", "", text)
    assert "channel_mute" not in re.sub(r"--.*", "", text)
