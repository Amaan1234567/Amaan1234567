import json
import os
import re
import urllib.request
from collections import Counter
from datetime import datetime, timezone

USERNAME = os.environ["GITHUB_ACTOR"]
TOKEN = os.environ["GITHUB_TOKEN"]

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
      }
    }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
      totalCount
      nodes {
        languages(first: 5, orderBy: {field: SIZE, direction: DESC}) {
          edges {
            size
            node {
              name
            }
          }
        }
      }
    }
  }
}
"""


def fetch_stats():
    req = urllib.request.Request(
        "[https://api.github.com/graphql](https://api.github.com/graphql)",
        data=json.dumps({"query": QUERY, "variables": {"login": USERNAME}}).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": "readme-stats-updater",
        },
    )
    with urllib.request.urlopen(req) as resp:
        payload = json.loads(resp.read().decode("utf-8"))

    user = payload["data"]["user"]
    commits = user["contributionsCollection"]["contributionCalendar"]["totalContributions"]
    repo_count = user["repositories"]["totalCount"]

    lang_bytes = Counter()
    for repo in user["repositories"]["nodes"]:
        for edge in repo["languages"]["edges"]:
            lang_bytes[edge["node"]["name"]] += edge["size"]

    top_langs = [lang for lang, _ in lang_bytes.most_common(5)]
    return commits, repo_count, ", ".join(top_langs)


def main():
    commits, repo_count, top_langs = fetch_stats()
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    replacement = (
        f":cccccccccccccccccccccccccccc:'.         # <!-- STATS:START -->\n"
        f".:cccccccccccccccccccccc:;,..            Contributions (12m): {commits}\n"
        f"  '::cccccccccccccc::;,.                 Public Repos: {repo_count}\n"
        f"                                         Top Languages: {top_langs}\n"
        f"                                         Updated: {timestamp}\n"
        f"                                         # <!-- STATS:END -->"
    )

    with open("README.md", "r", encoding="utf-8") as f:
        content = f.read()

    updated = re.sub(
        r":cccccccccccccccccccccccccccc:'\..*?# <!-- STATS:END -->",
        replacement,
        content,
        flags=re.DOTALL,
    )

    if updated != content:
        with open("README.md", "w", encoding="utf-8") as f:
            f.write(updated)


if __name__ == "__main__":
    main()