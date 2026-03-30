"""Real-time neural network panel visualizer."""
import pygame
import math
import neat
from utils.fonts import get_font
from utils.colors import (INPUT_NODE, HIDDEN_NODE, OUTPUT_NODE,
                           WEIGHT_POS, WEIGHT_NEG, PANEL_BG, PANEL_BORDER, HUD_ACCENT)
from ai.brain import INPUT_LABELS, OUTPUT_LABELS, MAX_INPUTS, MAX_OUTPUTS


class NeuralNetVisualizer:
    """Draws the best creature's neural network as a node-link diagram."""

    def __init__(self, rect):
        self.rect = rect
        self.font = None
        self.small_font = None
        self.frame_counter = 0

    def _ensure_fonts(self):
        if self.font is None:
            self.font = get_font(10, monospace=True)
            self.small_font = get_font(9, monospace=True)

    def render(self, surface, genome, config, net, generation=0,
               species_id=0, best_dist=0, node_values=None):
        """Draw the neural network panel."""
        self._ensure_fonts()
        self.frame_counter += 1

        # Panel background
        panel = pygame.Surface((self.rect.width, self.rect.height))
        panel.fill((8, 12, 16)) # #080C10
        
        # Header bar
        pygame.draw.rect(panel, (10, 21, 32), (0, 0, self.rect.width, 30)) # #0A1520
        pygame.draw.rect(panel, PANEL_BORDER, (0, 0, self.rect.width, self.rect.height), 1)

        # Header
        header = self.font.render(
            f"GEN {generation:03d} — SPECIES {species_id} — BEST: {best_dist:.0f}px",
            True, HUD_ACCENT)
        panel.blit(header, (10, 8))

        if genome is None or config is None:
            surface.blit(panel, self.rect.topleft)
            return

        # Compute node positions
        input_nodes, output_nodes, hidden_nodes, connections = self._get_network_topology(
            genome, config)

        node_positions = {}
        margin_x = 60
        margin_y = 45
        usable_w = self.rect.width - margin_x * 2
        usable_h = self.rect.height - margin_y - 30

        # Input nodes: left column
        num_used_inputs = min(len(input_nodes), 12)
        for i, node_id in enumerate(input_nodes[:num_used_inputs]):
            frac = (i + 0.5) / max(1, num_used_inputs)
            node_positions[node_id] = (margin_x, int(margin_y + frac * usable_h))

        # Output nodes: right column
        for i, node_id in enumerate(output_nodes):
            frac = (i + 0.5) / max(1, len(output_nodes))
            node_positions[node_id] = (
                self.rect.width - margin_x, int(margin_y + frac * usable_h))

        # Hidden nodes: middle area
        for i, node_id in enumerate(hidden_nodes):
            frac_x = 0.3 + 0.4 * ((i % 3) / max(1, 2))
            frac_y = (i + 0.5) / max(1, len(hidden_nodes))
            node_positions[node_id] = (
                int(margin_x + frac_x * usable_w),
                int(margin_y + frac_y * usable_h))

        # Create ONE line surface for all connections to avoid immense slowdowns
        line_surf = pygame.Surface((self.rect.width, self.rect.height), pygame.SRCALPHA)
        
        # Draw connections
        for conn_key, conn in connections.items():
            if conn_key[0] in node_positions and conn_key[1] in node_positions:
                start = node_positions[conn_key[0]]
                end = node_positions[conn_key[1]]
                weight = conn.weight
                enabled = conn.enabled

                if not enabled:
                    continue

                if abs(weight) < 0.3:
                    alpha = 38
                else:
                    alpha = 255

                color = WEIGHT_POS if weight >= 0 else WEIGHT_NEG
                width = max(1, min(4, int(abs(weight) * 1.5)))

                r, g, b = color
                pygame.draw.line(line_surf, (r, g, b, alpha), start, end, width)
                
                # Flow dots (animated)
                dist = math.hypot(end[0] - start[0], end[1] - start[1])
                speed = abs(weight) * 1.5
                if speed > 0 and dist > 0:
                    progress = ((self.frame_counter * speed) % dist) / dist
                    if weight < 0: progress = 1.0 - progress # Reverse flow for negative
                    dot_x = start[0] + (end[0] - start[0]) * progress
                    dot_y = start[1] + (end[1] - start[1]) * progress
                    pygame.draw.circle(line_surf, (255, 255, 255, alpha), (int(dot_x), int(dot_y)), 2)
                    
        panel.blit(line_surf, (0, 0))

        # Draw nodes
        all_nodes = ([(nid, INPUT_NODE, "in") for nid in input_nodes[:num_used_inputs]] +
                     [(nid, HIDDEN_NODE, "hid") for nid in hidden_nodes] +
                     [(nid, OUTPUT_NODE, "out") for nid in output_nodes])

        for node_id, color, ntype in all_nodes:
            if node_id not in node_positions:
                continue
            pos = node_positions[node_id]

            # Get activation value if available
            val = 0.0
            if node_values and node_id in node_values:
                val = node_values[node_id]

            # Active ring (pulsing) ONLY for hidden nodes
            if ntype == "hid" and abs(val) > 0.5:
                pulse = abs(math.sin(self.frame_counter * 0.13))
                ring_alpha = int(100 + 155 * pulse)
                ring_surf = pygame.Surface((30, 30), pygame.SRCALPHA)
                pygame.draw.circle(ring_surf, (255, 255, 255, ring_alpha), (15, 15), 14, 2)
                panel.blit(ring_surf, (pos[0] - 15, pos[1] - 15))

            # Node circle
            pygame.draw.circle(panel, color, pos, 8)
            pygame.draw.circle(panel, (40, 40, 40), pos, 8, 1)

            # Value text
            val_text = self.small_font.render(f"{val:.1f}", True, (200, 200, 200))
            panel.blit(val_text, (pos[0] - val_text.get_width() // 2,
                                  pos[1] - val_text.get_height() // 2))

            # Label for input/output nodes
            if ntype == "in":
                idx = input_nodes.index(node_id)
                if idx < len(INPUT_LABELS):
                    short = INPUT_LABELS[idx][:8]
                    label = self.small_font.render(short, True, (100, 100, 100))
                    panel.blit(label, (pos[0] - label.get_width() - 12, pos[1] - 5))
            elif ntype == "out":
                idx = output_nodes.index(node_id)
                if idx < len(OUTPUT_LABELS):
                    label = self.small_font.render(OUTPUT_LABELS[idx], True, (100, 100, 100))
                    panel.blit(label, (pos[0] + 12, pos[1] - 5))

        surface.blit(panel, self.rect.topleft)

    def _get_network_topology(self, genome, config):
        """Extract input, output, hidden nodes and connections from genome."""
        input_nodes = list(config.genome_config.input_keys)
        output_nodes = list(config.genome_config.output_keys)
        hidden_nodes = [k for k in genome.nodes.keys()
                        if k not in input_nodes and k not in output_nodes]
        connections = genome.connections
        return input_nodes, output_nodes, hidden_nodes, connections
