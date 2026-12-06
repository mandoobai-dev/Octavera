"""TEST FIXTURES ONLY: hand-written Dart used to test the game validators and the
generated shell locally. Real runs never use these; real runs use provider output."""

LOGIC = """import 'dart:math';

/// Dodge rules: pure Dart, seeded, positions normalised 0..1.
class GameLogic {
  GameLogic({int seed = 1}) : _rng = Random(seed);
  final Random _rng;
  double playerX = 0.5;
  final List<Obstacle> obstacles = [];
  double _time = 0;
  double _spawn = 0;
  int _lives = 3;

  int get score => _time.floor();
  bool get isOver => _lives <= 0;
  int get lives => _lives;

  void moveTo(double nx) => playerX = nx.clamp(0.0, 1.0);

  void step(double dt) {
    if (isOver) return;
    _time += dt;
    _spawn += dt;
    final gap = max(0.3, 0.9 - _time * 0.02);
    if (_spawn >= gap) {
      _spawn = 0;
      obstacles.add(Obstacle(_rng.nextDouble(), 0));
    }
    final speed = 0.4 + _time * 0.01;
    for (final o in obstacles) {
      o.y += dt * speed;
    }
    obstacles.removeWhere((o) {
      final hit = o.y > 0.9 && o.y < 1.0 && (o.x - playerX).abs() < 0.08;
      if (hit) _lives -= 1;
      return hit || o.y > 1.05;
    });
  }

  void reset() {
    playerX = 0.5;
    obstacles.clear();
    _time = 0;
    _spawn = 0;
    _lives = 3;
  }
}

class Obstacle {
  Obstacle(this.x, this.y);
  double x;
  double y;
}
"""

GAME = """import 'package:flame/components.dart';
import 'package:flame/events.dart';
import 'package:flame/game.dart';
import 'package:flutter/material.dart';
import 'package:PKG/game/game_logic.dart';

class AppGame extends FlameGame with PanDetector {
  AppGame({required this.onGameOver});
  final void Function(int score) onGameOver;
  final GameLogic logic = GameLogic();
  late final TextComponent hud;
  bool _reported = false;

  @override
  Color backgroundColor() => const Color(0xFF101820);

  @override
  Future<void> onLoad() async {
    hud = TextComponent(
      text: 'Score 0',
      position: Vector2(12, 12),
      textRenderer: TextPaint(style: const TextStyle(color: Color(0xFFFFFFFF), fontSize: 20)),
    );
    camera.viewport.add(hud);
  }

  @override
  void onPanUpdate(DragUpdateInfo info) {
    logic.moveTo(info.eventPosition.widget.x / size.x);
  }

  @override
  void update(double dt) {
    super.update(dt);
    logic.step(dt);
    hud.text = 'Score ${logic.score}  Lives ${logic.lives}';
    if (logic.isOver && !_reported) {
      _reported = true;
      onGameOver(logic.score);
    }
  }

  @override
  void render(Canvas canvas) {
    super.render(canvas);
    final p = Paint()..color = const Color(0xFF4DD0E1);
    canvas.drawRect(Rect.fromCenter(center: Offset(logic.playerX * size.x, size.y * 0.95), width: 40, height: 16), p);
    final o = Paint()..color = const Color(0xFFFF7043);
    for (final ob in logic.obstacles) {
      canvas.drawCircle(Offset(ob.x * size.x, ob.y * size.y), 10, o);
    }
  }
}
"""

TESTS = """import 'package:flutter_test/flutter_test.dart';
import 'package:PKG/game/game_logic.dart';

void main() {
  test('score rises with time', () {
    final g = GameLogic(seed: 1);
    for (var i = 0; i < 120; i++) {
      g.step(1 / 60);
    }
    expect(g.score, inInclusiveRange(1, 2));
  });

  test('moveTo clamps the player to the field', () {
    final g = GameLogic(seed: 1);
    g.moveTo(5);
    expect(g.playerX, 1.0);
    g.moveTo(-1);
    expect(g.playerX, 0.0);
  });

  test('standing still eventually loses all lives', () {
    final g = GameLogic(seed: 4);
    g.moveTo(0.0);
    for (var i = 0; i < 60000 && !g.isOver; i++) {
      g.step(1 / 60);
    }
    expect(g.isOver || g.lives < 3, true);
  });

  test('reset restores the start', () {
    final g = GameLogic(seed: 2);
    for (var i = 0; i < 600; i++) {
      g.step(1 / 60);
    }
    g.reset();
    expect(g.score, 0);
    expect(g.lives, 3);
    expect(g.obstacles.isEmpty, true);
  });
}
"""

SPEC = {"mechanic": "dodge", "controls": "drag_horizontal", "goal": "Survive as long as you can by dodging.",
        "scoring": "One point per second survived.", "lose_condition": "You lose after 3 hits.",
        "entities": ["player paddle at the bottom", "falling orange balls"],
        "rules_text": "Drag your finger left and right to dodge the falling balls. Three hits and it is over."}
