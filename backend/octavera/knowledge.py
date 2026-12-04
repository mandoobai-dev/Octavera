"""Octavera's own generation knowledge. Not per app: these rules apply to every
generated game. Flame calls listed here were compiled and analyzed against the
pinned version (see tests and docs/MILESTONE_NOTES.md); anything not listed is
unverified and the analyzer decides."""
from __future__ import annotations

FLAME_VERSION = "1.38.2"  # pinned exactly in generated pubspec.yaml

MECHANICS = {
    "dodge": "Player moves sideways to avoid falling obstacles; survive as long as possible.",
    "catch": "Player moves a basket or paddle sideways to catch falling good items and miss bad ones.",
    "runner": "Auto-moving player jumps (tap) over obstacles; distance is the score.",
    "breakout": "Paddle bounces a ball to break rows of bricks.",
    "shooter": "Player ship moves sideways and shoots; enemies descend in waves.",
    "tap_target": "Targets appear for a short time; the player taps them before they vanish.",
}
CONTROLS = ("drag_horizontal", "tap", "drag_free")

GAME_LOGIC_CONTRACT = """File lib/game/game_logic.dart. Pure Dart: import ONLY dart:math. No Flutter, no Flame, no dart:ui.
It must contain exactly this public API (more public members are allowed and expected):
  class GameLogic {
    GameLogic({int seed = 1});     // all randomness from one Random(seed)
    int get score;                 // never negative
    bool get isOver;               // true when the player has lost
    void step(double dt);          // advance by dt seconds; do nothing when isOver
    void reset();                  // back to the start state, score 0, isOver false
    // plus: input methods (for example void moveTo(double nx) with nx in 0..1), and public state the view draws.
  }
Positions are normalised 0..1 (x across, y down) so the logic does not depend on screen size.
Keep it deterministic: same seed and same calls give the same result. Never throw.
- Floating point: summing dt many times is inexact (120 steps of 1/60 is just under 2.0). Tests must never assert an exact time or score from accumulated dt. Use ranges (greaterThanOrEqualTo, lessThan) or step a little past the boundary.
"""

FLAME_API = f"""Flame {FLAME_VERSION} (verified to compile). Use ONLY these. Draw everything with shapes; there are NO image or audio assets.
Imports: package:flame/game.dart (FlameGame, GameWidget), package:flame/components.dart (PositionComponent, TextComponent, TimerComponent, Vector2, Anchor),
package:flame/events.dart (TapCallbacks, DragCallbacks, PanDetector, TapDownEvent, DragUpdateInfo), package:flame/collisions.dart (CollisionCallbacks, HasCollisionDetection, RectangleHitbox, CircleHitbox),
package:flutter/material.dart (Canvas, Paint, Colors, Color, TextStyle, Offset, Rect).
Game class: class AppGame extends FlameGame with PanDetector  (or TapCallbacks, HasCollisionDetection).
 - Color backgroundColor() => const Color(0xFF101820);   (override)
 - Future<void> onLoad() async {{ ... }}   (override; add components here)
 - void update(double dt) {{ super.update(dt); ... }}   (override)
 - void render(Canvas canvas) {{ super.render(canvas); ... draw with canvas.drawRect/drawCircle/drawRRect and Paint ... }}   (override)
 - size is a Vector2 (size.x, size.y) = canvas size in pixels.
HUD text: camera.viewport.add(TextComponent(text: 'Score 0', position: Vector2(12, 12), textRenderer: TextPaint(style: const TextStyle(color: Color(0xFFFFFFFF), fontSize: 20)))); change later with hud.text = '...'.
 (TextPaint is exported by package:flame/components.dart.)
Drag: override void onPanUpdate(DragUpdateInfo info) {{ final x = info.eventPosition.widget.x; }}   with PanDetector.
Tap: with TapCallbacks override void onTapDown(TapDownEvent event) {{ final p = event.localPosition; }}.
Components: class X extends PositionComponent with CollisionCallbacks; constructor passes position:, size:, anchor: to super; add(RectangleHitbox()) or add(CircleHitbox()) in onLoad;
 void onCollisionStart(Set<Vector2> points, PositionComponent other) {{ super.onCollisionStart(points, other); ... }}. The game needs `with HasCollisionDetection`.
Timers: add(TimerComponent(period: 1, repeat: true, onTick: () {{ ... }})).
Keep the game rules in GameLogic. AppGame reads logic.* each frame and draws it; AppGame calls logic.step(dt) in update.
When logic.isOver becomes true, call onGameOver(logic.score) exactly once.
Do NOT use: TapDetector, HasTappables, HasDraggables, Sprite, SpriteComponent, Flame.images, FlameAudio, loadSprite, AssetImage, any asset path, dart:io, network."""

GAME_APP_CONTRACT = """File lib/game/app_game.dart.
  class AppGame extends FlameGame (with the mixins you need) {
    AppGame({required this.onGameOver});
    final void Function(int score) onGameOver;
    final GameLogic logic = GameLogic();   // import 'package:<pkg>/game/game_logic.dart';
    ...
  }
The menu, game screen, game over panel, restart and high score are written by Octavera; you write only the game itself."""
