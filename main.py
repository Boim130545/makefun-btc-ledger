# Causal Momentum Strategy with Explicit State Machine
# Python 3.13 standard library only, strictly causal, deterministic, no network.

import json
import sys

HOLD = {"action": "hold"}

class AssetMemory:
    def __init__(self, name):
        self.name = name
        self.closes = []
        self.status = "flat"  # flat, pending_buy, holding, pending_sell
        self.entry_step = 0
        self.exit_step = -999
        self.pending_side = None

class Strategy:
    def __init__(self):
        self.universe = ["ETH", "SOL", "RAY"]
        self.assets = {a: AssetMemory(a) for a in self.universe}
        self.current_t = None
        self.step_idx = 0
        self.step_closes_buffer = {}
        self.current_decisions = {}

    def decide(self, line):
        try:
            c = json.loads(line)
        except Exception:
            return HOLD

        if not isinstance(c, dict):
            return HOLD

        asset, t, close_s = c.get("asset"), c.get("t"), c.get("close")
        if not asset or not isinstance(t, int) or not isinstance(close_s, str) or not close_s.isdigit():
            return HOLD

        close_val = int(close_s)

        # Check if new step t
        if self.current_t != t:
            if self.current_t is not None:
                self._finalize_step()
            
            self.current_t = t
            self.step_idx += 1
            self.step_closes_buffer = {}
            self.current_decisions = self._evaluate_decisions()

        self.step_closes_buffer[asset] = close_val
        decision = self.current_decisions.get(asset, HOLD)

        if decision.get("action") == "buy":
            self.assets[asset].status = "pending_buy"
            self.assets[asset].pending_side = "buy"
        elif decision.get("action") == "sell":
            self.assets[asset].status = "pending_sell"
            self.assets[asset].pending_side = "sell"

        if len(self.step_closes_buffer) == 3:
            self._finalize_step()

        return decision

    def finalize_stream(self):
        if self.step_closes_buffer:
            self._finalize_step()

    def _finalize_step(self):
        if not self.step_closes_buffer:
            return

        # 1. Update fills for pending actions
        for a_name, mem in self.assets.items():
            if mem.pending_side == "buy":
                mem.status = "holding"
                mem.entry_step = self.step_idx
                mem.pending_side = None
            elif mem.pending_side == "sell":
                mem.status = "flat"
                mem.exit_step = self.step_idx
                mem.pending_side = None

        # 2. Append closes to history
        for a_name, val in self.step_closes_buffer.items():
            self.assets[a_name].closes.append(val)
            if len(self.assets[a_name].closes) > 150:
                self.assets[a_name].closes.pop(0)

        self.step_closes_buffer = {}

    def _evaluate_decisions(self):
        decisions = {a: HOLD for a in self.universe}
        
        # Warmup 32 steps
        warmup_ready = all(len(m.closes) >= 32 for m in self.assets.values())
        if not warmup_ready:
            return decisions

        # Close positions at step 280
        if self.step_idx >= 280:
            for a_name, mem in self.assets.items():
                if mem.status == "holding":
                    decisions[a_name] = {"action": "sell", "pct": 100}
                    return decisions
            return decisions

        # Calculate momentum = average return close 12 step and 36 step
        mom_map = {}
        for a_name, mem in self.assets.items():
            closes = mem.closes
            c_curr = closes[-1]
            mom_12 = (c_curr - closes[-12]) / closes[-12] if len(closes) >= 12 else 0.0
            mom_36 = (c_curr - closes[-36]) / closes[-36] if len(closes) >= 36 else mom_12
            mom = (mom_12 + mom_36) / 2.0
            mom_map[a_name] = mom

        best_asset = max(mom_map, key=mom_map.get) if mom_map else None
        best_mom = mom_map.get(best_asset, -999.0) if best_asset else -999.0

        action_taken = False

        # 1. Check holding sell rule: holding minimal 48 step and momentum < -1%
        for a_name, mem in self.assets.items():
            if mem.status == "holding":
                hold_steps = self.step_idx - mem.entry_step
                mom = mom_map[a_name]
                if hold_steps >= 48 and mom < -0.01:
                    decisions[a_name] = {"action": "sell", "pct": 100}
                    action_taken = True
                    break

        if action_taken:
            return decisions

        # 2. Check buy rule: flat, momentum > 0, no new buys after step 272
        if self.step_idx <= 272:
            any_held_or_pending = any(m.status in ("holding", "pending_buy") for m in self.assets.values())
            if not any_held_or_pending:
                if best_asset and best_mom > 0.0:
                    best_mem = self.assets[best_asset]
                    cooldown_ok = (self.step_idx - best_mem.exit_step >= 32)
                    if cooldown_ok and best_mem.status == "flat":
                        decisions[best_asset] = {"action": "buy", "pct": 100}

        return decisions

def main():
    strat = Strategy()
    src = sys.stdin.buffer
    out = sys.stdout
    while True:
        raw = src.readline()
        if not raw:
            strat.finalize_stream()
            break
        line = raw.decode("utf-8", errors="replace").rstrip("\r\n")
        decision = strat.decide(line)
        out.write(json.dumps(decision, separators=(",", ":")) + "\n")
        out.flush()

if __name__ == "__main__":
    main()
