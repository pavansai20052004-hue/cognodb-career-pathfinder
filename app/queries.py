"""Centralized, parameterized Cypher used by the application.

Every user-supplied value is passed through the Neo4j driver parameter map.
No query is assembled with string concatenation.
"""

OVERVIEW = """
MATCH (n)
WITH count(n) AS nodes
MATCH ()-[r]->()
RETURN nodes, count(r) AS relationships
"""

LIST_ROLES = """
MATCH (role:Role)
OPTIONAL MATCH (role)-[:REQUIRES]->(skill:Skill)
RETURN role.slug AS slug, role.name AS name, role.summary AS summary,
       role.demand AS demand, role.salary AS salary,
       collect(DISTINCT skill.name) AS skills
ORDER BY role.demand DESC, role.name
"""

ROLE_DETAIL = """
MATCH (role:Role {slug: $slug})
OPTIONAL MATCH (role)-[req:REQUIRES]->(skill:Skill)
OPTIONAL MATCH (course:Course)-[:TEACHES]->(skill)
RETURN role.slug AS slug, role.name AS name, role.summary AS summary,
       role.demand AS demand, role.salary AS salary,
       collect(DISTINCT {name: skill.name, level: req.level}) AS requirements,
       collect(DISTINCT {slug: course.slug, name: course.name,
                         provider: course.provider, duration: course.duration}) AS courses
"""

CAREER_PATH = """
MATCH (target:Role {slug: $target_role})-[req:REQUIRES]->(missing:Skill)
WHERE NOT missing.name IN $skills
OPTIONAL MATCH path=(course:Course)-[:TEACHES]->(missing)
OPTIONAL MATCH (project:Project)-[:BUILDS]->(missing)
WITH target, missing, req, course, project, path
ORDER BY req.level DESC, course.rating DESC
RETURN target.name AS target,
       collect(DISTINCT {
         skill: missing.name,
         level: req.level,
         course: course.name,
         courseSlug: course.slug,
         provider: course.provider,
         duration: course.duration,
         project: project.name
       }) AS gaps
"""

MULTI_HOP_RECOMMENDATIONS = """
MATCH (known:Skill)
WHERE known.name IN $skills
MATCH path=(known)<-[:REQUIRES]-(bridge:Role)-[:ADJACENT_TO]->(next:Role)
MATCH (next)-[:REQUIRES]->(needed:Skill)
WHERE NOT needed.name IN $skills
RETURN next.slug AS slug, next.name AS role,
       collect(DISTINCT needed.name) AS missing,
       min(length(path)) AS hops
ORDER BY size(missing), role
LIMIT 4
"""

EXPLORE_GRAPH = """
MATCH (role:Role {slug: $slug})-[r1:REQUIRES]->(skill:Skill)
OPTIONAL MATCH (course:Course)-[r2:TEACHES]->(skill)
OPTIONAL MATCH (project:Project)-[r3:BUILDS]->(skill)
RETURN role, skill, course, project, type(r1) AS requirement,
       type(r2) AS teaching, type(r3) AS building
LIMIT 80
"""
