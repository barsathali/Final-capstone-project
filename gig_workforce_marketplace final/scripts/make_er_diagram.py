"""Regenerates docs/er_diagram.png (needs matplotlib)."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

T = {
 "Client": (0.5, 9.0, ["client_id PK", "name", "email UQ", "company", "created_at"]),
 "Job": (4.2, 9.0, ["job_id PK", "client_id FK", "title", "description", "budget", "status", "posted_at"]),
 "JobSkill": (8.0, 9.4, ["job_id PK,FK", "skill_id PK,FK"]),
 "Skill": (8.0, 6.4, ["skill_id PK", "name UQ"]),
 "FreelancerSkill": (8.0, 4.0, ["freelancer_id PK,FK", "skill_id PK,FK"]),
 "Freelancer": (4.2, 2.6, ["freelancer_id PK", "name", "email UQ", "headline", "hourly_rate", "created_at"]),
 "Proposal": (0.5, 5.0, ["proposal_id PK", "job_id FK", "freelancer_id FK", "amount", "match_score", "status",
                         "submitted_at", "UQ(job_id,freelancer_id)"]),
 "Contract": (0.5, -0.4, ["contract_id PK", "proposal_id FK UQ", "status", "agreed_amount", "payment_status",
                          "commission_rate", "commission_amount", "net_amount"]),
 "Review": (4.2, -1.6, ["review_id PK", "contract_id FK UQ", "rating 1-5", "comment", "created_at"]),
}
fig, ax = plt.subplots(figsize=(13, 12)); ax.set_xlim(0, 11.5); ax.set_ylim(-5, 11); ax.axis("off")
pos = {}
for n, (x, y, cols) in T.items():
    h = 0.38 * len(cols) + 0.9; w = 3.0
    ax.add_patch(FancyBboxPatch((x, y + 0.4 - h), w, h, boxstyle="round,pad=0.02", fc="#eef3fb", ec="#2b4c7e"))
    ax.add_patch(plt.Rectangle((x, y), w, 0.4, fc="#2b4c7e", ec="#2b4c7e"))
    ax.text(x + w / 2, y + 0.2, n, color="w", ha="center", va="center", weight="bold")
    for i, c in enumerate(cols):
        ax.text(x + 0.12, y - 0.2 - i * 0.38, c, va="center", fontsize=8.5)
    pos[n] = (x, y, w, h)

def mid(n, side):
    x, y, w, h = pos[n]; cy = y + 0.4 - h / 2
    return {"l": (x, cy), "r": (x + w, cy), "t": (x + w / 2, y + 0.4), "b": (x + w / 2, y + 0.4 - h)}[side]

def link(a, sa, b, sb, la, lb):
    p, q = mid(a, sa), mid(b, sb); ax.plot([p[0], q[0]], [p[1], q[1]], color="#444")
    ax.text(p[0] + (q[0] - p[0]) * .1, p[1] + (q[1] - p[1]) * .1 + .12, la, fontsize=9, weight="bold")
    ax.text(p[0] + (q[0] - p[0]) * .9, p[1] + (q[1] - p[1]) * .9 + .12, lb, fontsize=9, weight="bold")

link("Client", "r", "Job", "l", "1", "N"); link("Job", "r", "JobSkill", "l", "1", "N")
link("JobSkill", "b", "Skill", "t", "N", "1"); link("Skill", "b", "FreelancerSkill", "t", "1", "N")
link("FreelancerSkill", "l", "Freelancer", "r", "N", "1"); link("Job", "b", "Proposal", "r", "1", "N")
link("Freelancer", "l", "Proposal", "r", "1", "N"); link("Proposal", "b", "Contract", "t", "1", "0..1")
link("Contract", "r", "Review", "l", "1", "0..1")
ax.set_title("Gig Workforce & Freelance Talent Marketplace - ER diagram (9 entities)", fontsize=13, weight="bold")
plt.savefig("docs/er_diagram.png", dpi=120, bbox_inches="tight")
