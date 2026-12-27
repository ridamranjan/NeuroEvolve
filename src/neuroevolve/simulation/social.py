"""Local communication and optional energy transfers in the climate ecosystem."""

import tomllib
from dataclasses import asdict, replace
from heapq import nsmallest
from math import hypot
from pathlib import Path
from random import Random

from neuroevolve.biology.reproduction import Animal
from neuroevolve.core.config import SimulationConfig
from neuroevolve.intelligence.actions import Action
from neuroevolve.intelligence.social import SLOTS, TOKENS, Request, Social
from neuroevolve.simulation.climate import ClimateLayout, DynamicEcosystem, LocalView, scenario
from neuroevolve.simulation.scenarios import Ecology
from neuroevolve.world.weather import Climate


class SocialLayout(ClimateLayout):
    @property
    def widths(self) -> tuple[int, ...]:
        n, *hidden, m = super().widths
        return (n + SLOTS + TOKENS, *hidden, m + SLOTS + TOKENS + 1)


def preset(path: Path) -> tuple[SimulationConfig, Ecology, Climate, Social]:
    doc = tomllib.loads(path.read_text(encoding="utf8"))
    if set(doc) != {"base", "social"} or not isinstance(doc["base"], dict):
        raise ValueError("Expected base and social tables")
    base = doc["base"]
    if "preset" not in base or set(base) - {"preset", "food", "water", "population", "predators"}:
        raise ValueError("Invalid social base")
    cfg, eco, climate = scenario(path.parent / base["preset"])
    overrides = {"initial_" + k: v for k, v in base.items() if k in ("food", "water", "population")}
    return (
        replace(cfg, **overrides),
        replace(eco, predators=base.get("predators", eco.predators)),
        climate,
        Social(**doc["social"]),
    )


def alignment(a: tuple[float, float], b: tuple[float, float]) -> float | None:
    norm = hypot(*a) * hypot(*b)
    return (a[0] * b[0] + a[1] * b[1]) / norm if norm else None


class Society(DynamicEcosystem):
    reference_queries = False

    def __init__(self, config: SimulationConfig, eco: Ecology, climate: Climate, social: Social):
        if social.enabled and (not climate.enabled or config.controller.mode != "neural"):
            raise ValueError("Social trials require a dynamic neural preset")
        self.social = social
        self.dynamic_layout = SocialLayout if social.enabled else ClimateLayout
        super().__init__(config, eco, climate)

    def reset(self) -> None:
        super().reset()
        self.memory = {c.id: self.fresh() for c in self.creatures} if self.social.enabled else {}
        self.messages: dict[int, tuple[int, int]] = {}
        self.history: list[dict] = []
        self.requests: dict[int, Request] = {}
        self.stats = dict.fromkeys(
            (
                "steps",
                "pairs",
                "distance",
                "moving",
                "cosine",
                "sent",
                "delivered",
                "transfers",
                "received",
                "recipient_alive",
                "recipient_energy",
            ),
            0,
        )
        self.pending: list[tuple[int, int]] = []
        self.recent: dict[int, list[dict]] = {}

    def fresh(self) -> tuple[float, ...]:
        return (self.social.initial,) * self.social.capacity if self.social.enabled else ()

    def neighbours(self, c: Animal, radius: float) -> list[tuple[float, int]]:
        if not self.reference_queries and radius <= 5 * self.grid.size:
            hits = [
                (d, uid)
                for d, uid in self.grid.centers(c.x, c.y, radius)
                if uid != c.id and uid in self.live and self.live[uid].alive
            ]
            hits.sort()
            return hits[:8]
        return nsmallest(
            8,
            (
                (d, o.id)
                for o in self.grid.nearby(c.x, c.y, radius)
                if o.id != c.id
                and o.id in self.live
                and self.live[o.id].alive
                and (d := hypot(o.x - c.x, o.y - c.y)) <= radius
            ),
        )

    def receive(self, uid: int, peers: list[tuple[float, int]]) -> tuple[int, int, int] | None:
        choices = []
        for _, sender in peers:
            if sender in self.messages:
                sent, token = self.messages[sender]
                if 0 < self.ticks - sent <= self.social.lifetime:
                    choices.append((sender, sent, token))
        if not choices:
            return None
        if self.social.shuffle:
            rng = Random(f"{self.config.seed}/{self.ticks}/{uid}")
            return rng.choice(choices)
        return choices[0]

    def choose(self, views: list[LocalView]) -> list[Action]:
        if not self.social.enabled:
            return super().choose(views)
        self.requests = {}
        self.links = {}
        self.positions = {c.id: (c.x, c.y) for c in self.creatures}
        self.stats["steps"] += len(views)
        for c, v in zip(self.creatures, views, strict=True):
            peers = self.neighbours(c, self.social.radius)
            if peers:
                distance, other = peers[0]
                self.links[c.id] = other
                self.stats["distance"] += distance
                self.stats["pairs"] += 1
            msg = self.receive(c.id, peers) if self.social.signals else None
            token = msg[2] if msg else 0
            mem = self.memory[c.id]
            inputs = (
                *v,
                *mem,
                *([0.0] * (SLOTS - len(mem))),
                *(int(token == i + 1) for i in range(TOKENS)),
            )
            req = Request.decode(c.brain.forward(inputs), self.social)
            self.requests[c.id] = req
            self.memory[c.id] = req.memory
            if msg:
                self.stats["delivered"] += 1
                self.record(
                    "delivery",
                    msg[0],
                    c.id,
                    sent=msg[1],
                    token=token,
                    action=req.action,
                    memory=mem,
                )
        return [r.action for r in self.requests.values()]

    def record(self, kind: str, sender: int, receiver: int | None, **details: object) -> None:
        event = {
            "tick": self.ticks,
            "kind": kind,
            "sender": sender,
            "receiver": receiver,
            **details,
        }
        self.history.append(event)
        self.remember_event(event)

    def remember_event(self, event: dict) -> None:
        for uid in {event["sender"], event["receiver"]}:
            if uid is not None and uid in self.memory:
                self.recent[uid] = [*self.recent.get(uid, [])[-2:], event]

    def latest(self, uid: int) -> list[dict]:
        return list(self.recent.get(uid, ()))[::-1]

    def interact(self) -> None:
        if not self.social.enabled:
            return
        moves = {
            c.id: (c.x - self.positions[c.id][0], c.y - self.positions[c.id][1])
            for c in self.creatures
        }
        for uid, other in self.links.items():
            value = alignment(moves[uid], moves[other])
            if value is not None:
                self.stats["cosine"] += value
                self.stats["moving"] += 1
        for donor, uid in self.pending:
            c = self.live.get(uid)
            alive = bool(c and c.alive)
            self.stats["recipient_alive"] += int(alive)
            self.stats["recipient_energy"] += c.energy if alive else 0
            self.record(
                "followup",
                donor,
                uid,
                alive=alive,
                energy=c.energy if alive else None,
                action=self.requests[uid].action if c else None,
            )
        self.pending = []
        s = self.social
        for c in self.creatures:
            req = self.requests[c.id]
            if c.alive and req.token and c.energy >= s.cost:
                c.energy -= s.cost
                self.log.flows["signal_cost"] += s.cost
                self.messages[c.id] = (self.ticks, req.token)
                self.stats["sent"] += 1
                self.record("send", c.id, None, token=req.token, cost=s.cost, memory=req.memory)
        # Reserve against post-feeding balances. Incoming energy cannot fund another gift.
        budgets = {c.id: c.energy for c in self.creatures}
        for c in self.creatures:
            offer = self.requests[c.id].offer
            if c.alive and offer and (peers := self.neighbours(c, s.contact)):
                self.transfer(c, self.live[peers[0][1]], min(budgets[c.id], s.amount * offer))

    def transfer(self, donor: Animal, recipient: Animal, amount: float) -> None:
        efficiency = self.social.efficiency
        debit = min(
            amount, donor.energy, (recipient.genome.max_energy - recipient.energy) / efficiency
        )
        if debit <= 0:
            return
        benefit = debit * efficiency
        donor.energy -= debit
        recipient.energy += benefit
        self.log.flows["sharing_loss"] += debit - benefit
        self.stats["transfers"] += 1
        self.stats["received"] += benefit
        self.pending.append((donor.id, recipient.id))
        self.record("transfer", donor.id, recipient.id, cost=debit, benefit=benefit)

    def step(self) -> None:
        super().step()
        if self.social.enabled:
            ids = {c.id for c in self.creatures}
            self.memory = {i: self.memory[i] if i in self.memory else self.fresh() for i in ids}
            self.requests = {i: r for i, r in self.requests.items() if i in ids}
            self.messages = {
                i: m
                for i, m in self.messages.items()
                if i in ids and self.ticks - m[0] <= self.social.lifetime
            }
            self.recent = {i: v for i, v in self.recent.items() if i in ids}

    def measures(self) -> dict:
        s = self.stats
        completed = s["transfers"] - len(self.pending)
        return {
            "alignment": s["cosine"] / s["moving"] if s["moving"] else None,
            "distance": s["distance"] / s["pairs"] if s["pairs"] else None,
            "transfers_per_1000": 1000 * s["transfers"] / s["steps"] if s["steps"] else None,
            "recipient_survival": s["recipient_alive"] / completed if completed else None,
            "recipient_energy": s["recipient_energy"] / completed if completed else None,
            "mean_energy": sum(c.energy for c in self.creatures) / len(self.creatures)
            if self.creatures
            else None,
            "population": len(self.creatures),
        }

    def report(self) -> dict:
        data = super().report()
        if self.social.enabled:
            data.update(
                social=asdict(self.social),
                interactions=self.history,
                totals=self.stats,
                measures=self.measures(),
                memory=sorted(self.memory.items()),
            )
        return data
