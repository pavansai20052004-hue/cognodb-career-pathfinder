from collections import defaultdict

from app.data import load_seed_data


class MemoryGraph:
    """Deterministic local fallback with the same response contract as CognoDB."""

    mode = "demo"

    def __init__(self) -> None:
        self.data = load_seed_data()
        self.skills = {item["slug"]: item for item in self.data["skills"]}
        self.roles = {item["slug"]: item for item in self.data["roles"]}
        self.courses = {item["slug"]: item for item in self.data["courses"]}
        self.projects = {item["slug"]: item for item in self.data["projects"]}
        self.by_skill: dict[str, dict[str, list[dict]]] = defaultdict(lambda: {"courses": [], "projects": []})
        for course in self.data["courses"]:
            for skill in course["teaches"]:
                self.by_skill[skill]["courses"].append(course)
        for project in self.data["projects"]:
            for skill in project["builds"]:
                self.by_skill[skill]["projects"].append(project)

    def health(self) -> dict:
        return {"ok": True, "mode": self.mode, "message": "Interactive demo dataset is active."}

    def overview(self) -> dict:
        node_count = sum(len(self.data[key]) for key in ("skills", "roles", "courses", "projects"))
        relationship_count = sum(len(role["requires"]) for role in self.data["roles"])
        relationship_count += sum(len(course["teaches"]) for course in self.data["courses"])
        relationship_count += sum(len(project["builds"]) for project in self.data["projects"])
        relationship_count += sum(len(role.get("adjacent_to", [])) for role in self.data["roles"])
        return {
            "nodes": node_count,
            "relationships": relationship_count,
            "roles": len(self.roles),
            "skills": len(self.skills),
            "mode": self.mode,
        }

    def list_roles(self) -> list[dict]:
        result = []
        for role in sorted(self.roles.values(), key=lambda item: (-item["demand"], item["name"])):
            result.append(
                {
                    **{key: role[key] for key in ("slug", "name", "summary", "demand", "salary")},
                    "skills": [self.skills[item["skill"]]["name"] for item in role["requires"]],
                }
            )
        return result

    def role_detail(self, slug: str) -> dict | None:
        role = self.roles.get(slug)
        if not role:
            return None
        requirements = []
        courses = []
        for requirement in role["requires"]:
            skill = self.skills[requirement["skill"]]
            requirements.append({"name": skill["name"], "slug": skill["slug"], "level": requirement["level"]})
            courses.extend(self.by_skill[skill["slug"]]["courses"])
        unique_courses = {item["slug"]: item for item in courses}
        return {
            **{key: role[key] for key in ("slug", "name", "summary", "demand", "salary")},
            "requirements": requirements,
            "courses": list(unique_courses.values()),
        }

    def career_path(self, skills: list[str], target_role: str) -> dict | None:
        role = self.roles.get(target_role)
        if not role:
            return None
        normalized = {item.casefold() for item in skills}
        gaps = []
        for requirement in sorted(role["requires"], key=lambda item: -item["level"]):
            skill = self.skills[requirement["skill"]]
            if skill["name"].casefold() in normalized or skill["slug"].casefold() in normalized:
                continue
            resources = self.by_skill[skill["slug"]]
            course = max(resources["courses"], key=lambda item: item["rating"], default={})
            project = resources["projects"][0] if resources["projects"] else {}
            gaps.append(
                {
                    "skill": skill["name"],
                    "level": requirement["level"],
                    "course": course.get("name"),
                    "courseSlug": course.get("slug"),
                    "provider": course.get("provider"),
                    "duration": course.get("duration"),
                    "project": project.get("name"),
                }
            )
        known_slugs = {
            slug
            for slug, skill in self.skills.items()
            if skill["name"].casefold() in normalized or slug.casefold() in normalized
        }
        recommendations = []
        for candidate in self.roles.values():
            if candidate["slug"] == target_role:
                continue
            required = {item["skill"] for item in candidate["requires"]}
            overlap = len(required & known_slugs)
            if overlap:
                recommendations.append(
                    {
                        "slug": candidate["slug"],
                        "role": candidate["name"],
                        "missing": [self.skills[item]["name"] for item in sorted(required - known_slugs)],
                        "hops": 2,
                        "overlap": overlap,
                    }
                )
        recommendations.sort(key=lambda item: (-item["overlap"], len(item["missing"]), item["role"]))
        progress = round(100 * (len(role["requires"]) - len(gaps)) / len(role["requires"]))
        return {
            "target": role["name"],
            "target_slug": target_role,
            "progress": progress,
            "gaps": gaps,
            "recommendations": recommendations[:4],
        }

    def explore(self, slug: str) -> dict | None:
        role = self.roles.get(slug)
        if not role:
            return None
        nodes = [{"id": f"role:{slug}", "label": role["name"], "kind": "role", "group": "role"}]
        edges = []
        seen = {f"role:{slug}"}
        for requirement in role["requires"]:
            skill = self.skills[requirement["skill"]]
            skill_id = f"skill:{skill['slug']}"
            if skill_id not in seen:
                nodes.append(
                    {
                        "id": skill_id,
                        "label": skill["name"],
                        "kind": "skill",
                        "group": "skill",
                        "level": requirement["level"],
                    }
                )
                seen.add(skill_id)
            edges.append({"source": f"role:{slug}", "target": skill_id, "type": "REQUIRES"})
            for course in self.by_skill[skill["slug"]]["courses"][:2]:
                course_id = f"course:{course['slug']}"
                if course_id not in seen:
                    nodes.append({"id": course_id, "label": course["name"], "kind": "course", "group": "course"})
                    seen.add(course_id)
                edges.append({"source": course_id, "target": skill_id, "type": "TEACHES"})
            for project in self.by_skill[skill["slug"]]["projects"][:1]:
                project_id = f"project:{project['slug']}"
                if project_id not in seen:
                    nodes.append({"id": project_id, "label": project["name"], "kind": "project", "group": "project"})
                    seen.add(project_id)
                edges.append({"source": project_id, "target": skill_id, "type": "BUILDS"})
        return {"nodes": nodes, "edges": edges}
