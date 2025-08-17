# 🧪 Automated Test Specifications
## Kaiju Guardians: Comprehensive Character Testing Implementation

> **Document Version**: 1.0  
> **Test Design Date**: 2025-08-17  
> **Status**: Ready for Implementation  
> **Priority**: Critical - Production Readiness

---

## 📋 Test Suite Architecture

### Core Test Categories

```python
# Test Suite Structure
tests/comprehensive/
├── test_character_abilities_comprehensive.py      # All 13 abilities
├── test_character_synergy_validation.py          # Cross-character interactions
├── test_combat_integration_scenarios.py          # Enhanced combat testing
├── test_performance_benchmarks.py                # Performance validation
├── test_balance_validation.py                    # Character balance testing
├── test_edge_cases_robustness.py                # Edge case handling
└── test_production_readiness.py                  # Final validation
```

---

## 🦖 Character Ability Test Specifications

### Godzilla - The Abyssal Warden Tests

#### Test Class: `TestGodzillaAbilities`

```python
class TestGodzillaAbilities(unittest.TestCase):
    """Comprehensive tests for Godzilla's abilities."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.factory = KaijuFactory()
        self.godzilla = self.factory.create_godzilla(level=5)
        self.mock_enemies = [MockEnemy() for _ in range(3)]
    
    def test_atomic_breath_functionality(self):
        """Test Atomic Breath ability execution and effects."""
        # Test Prerequisites
        assert self.godzilla.has_ability("atomic_breath")
        atomic_breath = self.godzilla.get_ability("atomic_breath")
        
        # Test Metadata Validation
        assert atomic_breath.metadata.name == "atomic_breath"
        assert atomic_breath.metadata.damage == 120.0
        assert atomic_breath.metadata.cooldown == 8.0
        assert atomic_breath.metadata.elemental_type == "atomic"
        assert atomic_breath.metadata.range == 15.0
        
        # Test Ability Execution
        targets_in_line = self.mock_enemies[:2]
        success = atomic_breath.use(targets_in_line=targets_in_line)
        
        # Validation
        assert success
        assert atomic_breath.is_on_cooldown()
        assert all(enemy.health < enemy.max_health for enemy in targets_in_line)
        
        # Test Piercing Damage (damage reduction per target)
        assert targets_in_line[0].damage_taken > targets_in_line[1].damage_taken
        
        # Performance Validation
        execution_time = atomic_breath.last_execution_time
        assert execution_time < 0.001  # <1ms
        
    def test_tail_whip_area_damage(self):
        """Test Tail Whip area attack and knockback."""
        tail_whip = self.godzilla.get_ability("tail_whip")
        
        # Setup area targets
        enemies_in_range = self.mock_enemies
        
        # Execute ability
        success = tail_whip.use(enemies_in_range=enemies_in_range)
        
        # Validate area damage
        assert success
        assert all(enemy.health < enemy.max_health for enemy in enemies_in_range)
        
        # Validate knockback effects
        for enemy in enemies_in_range:
            assert hasattr(enemy, 'knockback_applied')
            assert enemy.knockback_applied
            
    def test_abyssal_rage_ultimate(self):
        """Test Abyssal Rage ultimate ability."""
        abyssal_rage = self.godzilla.get_ability("abyssal_rage")
        
        # Test activation
        success = abyssal_rage.use()
        assert success
        assert abyssal_rage.is_active
        
        # Test damage immunity
        initial_health = self.godzilla.stats.current_health
        damage_taken = self.godzilla.take_damage(100.0, "physical", "test")
        assert damage_taken == 0.0  # Should be immune
        assert self.godzilla.stats.current_health == initial_health
        
        # Test rage effects
        rage_effects = abyssal_rage._active_effects.get("abyssal_rage")
        assert rage_effects is not None
        assert rage_effects["damage_immunity"] is True
        assert rage_effects["damage_multiplier"] == 1.5
        
    def test_regenerative_healing_passive(self):
        """Test Regenerative Healing passive ability."""
        regen = self.godzilla.get_ability("regenerative_healing")
        
        # Damage character first
        self.godzilla.take_damage(200.0, "physical", "test")
        initial_health = self.godzilla.stats.current_health
        
        # Test healing over time
        regen._update_active_effects(1.0)  # 1 second
        
        # Validate healing
        assert self.godzilla.stats.current_health > initial_health
        
        # Test low health bonus healing
        self.godzilla.stats.current_health = 100.0  # Below 30%
        initial_low_health = self.godzilla.stats.current_health
        regen._update_active_effects(1.0)
        
        healing_at_low_health = self.godzilla.stats.current_health - initial_low_health
        # Should be double healing when below 30%
        assert healing_at_low_health >= 30.0  # 15 base * 2.0 multiplier
```

### Kong - The Primal Guardian Tests

#### Test Class: `TestKongAbilities`

```python
class TestKongAbilities(unittest.TestCase):
    """Comprehensive tests for Kong's abilities."""
    
    def test_barrel_throw_physics(self):
        """Test Barrel Throw physics-based mechanics."""
        kong = self.factory.create_kong(level=5)
        barrel_throw = kong.get_ability("barrel_throw")
        
        # Test projectile mechanics
        targets_hit = [
            {"enemy": MockEnemy(), "direct_hit": True},
            {"enemy": MockEnemy(), "direct_hit": False}  # Area hit
        ]
        
        success = barrel_throw.use(targets_hit=targets_hit)
        assert success
        
        # Validate direct vs area damage
        direct_hit_enemy = targets_hit[0]["enemy"]
        area_hit_enemy = targets_hit[1]["enemy"]
        
        assert direct_hit_enemy.damage_taken > area_hit_enemy.damage_taken
        assert direct_hit_enemy.knockback_applied
        
    def test_thunder_fist_chain_lightning(self):
        """Test Thunder Fist chain lightning mechanics."""
        kong = self.factory.create_kong(level=5)
        thunder_fist = kong.get_ability("thunder_fist")
        
        primary_target = MockEnemy()
        chain_targets = [MockEnemy(), MockEnemy()]
        
        success = thunder_fist.use(
            target=primary_target,
            chain_targets=chain_targets
        )
        
        assert success
        
        # Validate primary target damage and stun
        assert primary_target.health < 100.0
        assert "stunned" in primary_target.status_effects
        
        # Validate chain damage reduction
        for i, target in enumerate(chain_targets):
            assert target.health < 100.0
            expected_multiplier = max(0.4, 1.0 - (i * 0.3))
            # Damage should decrease with each chain jump
            
    def test_climbing_leap_mobility(self):
        """Test Climbing Leap enhanced mobility."""
        kong = self.factory.create_kong(level=5)
        climbing_leap = kong.get_ability("climbing_leap")
        
        start_position = kong.position
        target_position = (50.0, 100.0)
        
        success = climbing_leap.use(target_position=target_position)
        assert success
        
        # Validate movement effect activation
        leap_effects = climbing_leap._active_effects.get("climbing_leap")
        assert leap_effects is not None
        assert leap_effects["can_climb"] is True
        assert leap_effects["immune_to_ground_effects"] is True
        
    def test_primal_rage_enhancement(self):
        """Test Primal Rage enhancement effects."""
        kong = self.factory.create_kong(level=5)
        primal_rage = kong.get_ability("primal_rage")
        
        success = primal_rage.use()
        assert success
        
        # Validate enhancement effects
        rage_effects = primal_rage._active_effects.get("primal_rage")
        assert rage_effects["speed_multiplier"] == 1.8
        assert rage_effects["attack_multiplier"] == 1.4
        assert rage_effects["cooldown_reduction"] == 0.5
        
    def test_environmental_awareness_passive(self):
        """Test Environmental Awareness passive ability."""
        kong = self.factory.create_kong(level=5)
        env_awareness = kong.get_ability("environmental_awareness")
        
        # Test interaction range bonus
        test_distance = 6.0  # Within bonus range
        can_interact = env_awareness.can_interact_with("barrel", test_distance)
        assert can_interact
        
        # Test beyond normal range but within bonus
        far_distance = 12.0  # Beyond normal range
        can_interact_far = env_awareness.can_interact_with("barrel", far_distance)
        assert not can_interact_far
```

### Suko - The Tunnel Runner Tests

#### Test Class: `TestSukoAbilities`

```python
class TestSukoAbilities(unittest.TestCase):
    """Comprehensive tests for Suko's abilities."""
    
    def test_heat_dash_mechanics(self):
        """Test Heat Dash kinetic burst and phasing."""
        suko = self.factory.create_suko(level=5)
        heat_dash = suko.get_ability("heat_dash")
        
        enemies_in_path = [MockEnemy(), MockEnemy()]
        
        success = heat_dash.use(
            direction=(1.0, 0.0),
            distance=8.0,
            enemies_in_path=enemies_in_path
        )
        
        assert success
        
        # Validate heat damage and burn effects
        for enemy in enemies_in_path:
            assert enemy.health < 100.0
            assert "burning" in enemy.status_effects
            
        # Validate dash effects
        dash_effects = heat_dash._active_effects.get("heat_dash")
        assert dash_effects["phase_through_hazards"] is True
        assert dash_effects["heat_trail"] is True
        
    def test_crystal_trap_deployment(self):
        """Test Crystal Trap deployment and triggering."""
        suko = self.factory.create_suko(level=5)
        crystal_trap = suko.get_ability("crystal_trap")
        
        # Test deployment
        trap_position = (10.0, 15.0)
        success = crystal_trap.use(target_position=trap_position)
        assert success
        
        # Validate trap creation
        active_traps = crystal_trap.get_active_traps()
        assert len(active_traps) == 1
        assert active_traps[0]["position"].x == 10.0
        assert active_traps[0]["position"].y == 15.0
        
        # Test manual triggering
        enemies_in_range = [MockEnemy(Position(12, 17)), MockEnemy(Position(8, 13))]
        damage_dealt = crystal_trap.trigger_trap(
            active_traps[0]["id"], 
            enemies_in_range
        )
        
        assert damage_dealt > 0
        assert len(crystal_trap.get_active_traps()) == 0  # Trap consumed
        
        # Validate area damage and effects
        for enemy in enemies_in_range:
            assert enemy.health < 100.0
            assert "crystal_shards" in enemy.status_effects
            
    def test_tunnel_instinct_time_dilation(self):
        """Test Tunnel Instinct time dilation mechanics."""
        suko = self.factory.create_suko(level=5)
        tunnel_instinct = suko.get_ability("tunnel_instinct")
        
        success = tunnel_instinct.use()
        assert success
        
        # Validate time dilation
        assert tunnel_instinct.is_time_dilated()
        time_scale = tunnel_instinct.get_time_scale()
        assert time_scale == 0.3  # 30% time speed
        
        # Validate instinct effects
        effects = tunnel_instinct._active_effects.get("tunnel_instinct")
        assert effects["enhanced_awareness"] is True
        assert effects["dodge_chance_bonus"] == 0.4
        
    def test_volcanic_bloom_ultimate(self):
        """Test Volcanic Bloom ultimate ability."""
        suko = self.factory.create_suko(level=5)
        volcanic_bloom = suko.get_ability("volcanic_bloom")
        
        # Set movement speed for damage scaling
        suko._movement_speed = 20.0  # High speed for bonus
        
        enemies_in_area = [MockEnemy(), MockEnemy()]
        bloom_center = (10.0, 10.0)
        
        success = volcanic_bloom.use(
            target_position=bloom_center,
            enemies_in_area=enemies_in_area
        )
        
        assert success
        
        # Validate area effects
        for enemy in enemies_in_area:
            assert enemy.health < 100.0
            assert "confused" in enemy.status_effects
            assert "slowed" in enemy.status_effects
            
        # Validate speed-based damage scaling
        bloom_effects = volcanic_bloom._active_effects.get("volcanic_bloom")
        assert bloom_effects["crystal_density"] >= 1.0
```

---

## 🤝 Character Synergy Validation Tests

### Test Class: `TestCharacterSynergies`

```python
class TestCharacterSynergies(unittest.TestCase):
    """Test cross-character synergy mechanics."""
    
    def test_godzilla_kong_titan_bond(self):
        """Test Titan Bond synergy between Godzilla and Kong."""
        godzilla = self.factory.create_godzilla(level=5)
        kong = self.factory.create_kong(level=5)
        
        # Test Godzilla synergy with Kong
        synergy_bonus = godzilla.calculate_synergy_bonus([kong])
        assert synergy_bonus >= 1.15  # Minimum 15% bonus
        assert synergy_bonus <= 1.5   # Maximum cap
        
        # Test Kong synergy with Godzilla
        kong_synergy = kong.calculate_synergy_bonus([godzilla])
        assert kong_synergy >= 1.15
        
    def test_all_characters_team_synergy(self):
        """Test synergy with all three characters."""
        godzilla = self.factory.create_godzilla(level=5)
        kong = self.factory.create_kong(level=5)
        suko = self.factory.create_suko(level=5)
        
        # Test each character's synergy with the other two
        godzilla_team_synergy = godzilla.calculate_synergy_bonus([kong, suko])
        kong_team_synergy = kong.calculate_synergy_bonus([godzilla, suko])
        suko_team_synergy = suko.calculate_synergy_bonus([godzilla, kong])
        
        # All should have synergy bonuses
        synergies = [godzilla_team_synergy, kong_team_synergy, suko_team_synergy]
        assert all(bonus > 1.0 for bonus in synergies)
        
        # Test synergy cap (should not exceed 60% for Suko, 50% for others)
        assert godzilla_team_synergy <= 1.5
        assert kong_team_synergy <= 1.5
        assert suko_team_synergy <= 1.6  # Suko has higher cap
        
    def test_elemental_affinity_synergies(self):
        """Test elemental affinity synergy calculations."""
        # Test atomic synergy
        godzilla1 = self.factory.create_godzilla(level=5)
        godzilla2 = self.factory.create_godzilla(level=5)
        
        atomic_synergy = godzilla1.calculate_synergy_bonus([godzilla2])
        assert atomic_synergy > 1.0  # Should have elemental synergy
        
        # Test thunder synergy
        kong1 = self.factory.create_kong(level=5)
        kong2 = self.factory.create_kong(level=5)
        
        thunder_synergy = kong1.calculate_synergy_bonus([kong2])
        assert thunder_synergy > 1.0
        
    def test_combat_style_synergies(self):
        """Test combat style synergy bonuses."""
        agile_characters = [
            self.factory.create_kong(level=5),
            self.factory.create_suko(level=5)
        ]
        
        # Test agile character synergies
        kong_agile_synergy = agile_characters[0].calculate_synergy_bonus([agile_characters[1]])
        suko_agile_synergy = agile_characters[1].calculate_synergy_bonus([agile_characters[0]])
        
        assert kong_agile_synergy > 1.0
        assert suko_agile_synergy > 1.0
```

---

## ⚔️ Combat Integration Test Specifications

### Test Class: `TestEnhancedCombatIntegration`

```python
class TestEnhancedCombatIntegration(unittest.TestCase):
    """Test enhanced combat system integration."""
    
    def test_three_character_combat_scenario(self):
        """Test comprehensive three-character combat."""
        # Setup enhanced combat system
        enhanced_combat = CombatMechanicsFactory.create_enhanced_combat_system()
        zone_id = CombatMechanicsFactory.create_test_combat_zone()
        
        # Create participants
        participants = [
            self.factory.create_godzilla(level=8),
            self.factory.create_kong(level=8),
            self.factory.create_suko(level=8)
        ]
        
        # Start combat
        combat_id = enhanced_combat.start_combat(participants, zone_id)
        
        # Validate combat initialization
        info = enhanced_combat.get_combat_info(combat_id)
        assert len(info["participants"]) == 3
        assert info["enhanced_features"]["combo_system"]
        assert info["enhanced_features"]["tactical_positioning"]
        assert info["enhanced_features"]["environmental_interaction"]
        
        # Test ability usage in combat
        atomic_breath_action = CombatAction(
            action_id="atomic_breath_test",
            actor_id=participants[0].combat_id,
            action_type=ActionType.ABILITY,
            target_ids=[participants[1].combat_id],
            ability_name="atomic_breath"
        )
        
        success = enhanced_combat.submit_action(combat_id, atomic_breath_action)
        assert success
        
        # Validate enhanced mechanics processing
        updated_info = enhanced_combat.get_combat_info(combat_id)
        analytics = updated_info.get("analytics", {})
        
        # Should have processed at least one action
        assert analytics.get("total_actions", 0) > 0
        
    def test_combo_system_integration(self):
        """Test combo system with enhanced combat."""
        enhanced_combat = CombatMechanicsFactory.create_enhanced_combat_system()
        combo_system = enhanced_combat.combo_system
        
        # Test combo availability for each character
        godzilla = self.factory.create_godzilla(level=5)
        available_combos = combo_system.get_available_combos(godzilla)
        
        godzilla_combo_names = [combo.name for combo in available_combos]
        assert "Atomic Devastation" in godzilla_combo_names
        
        kong = self.factory.create_kong(level=5)
        kong_combos = combo_system.get_available_combos(kong)
        kong_combo_names = [combo.name for combo in kong_combos]
        assert "Thunder Strike" in kong_combo_names
        
        suko = self.factory.create_suko(level=5)
        suko_combos = combo_system.get_available_combos(suko)
        suko_combo_names = [combo.name for combo in suko_combos]
        assert "Heat Rush" in suko_combo_names
        
    def test_environmental_interaction_integration(self):
        """Test environmental interaction system."""
        enhanced_combat = CombatMechanicsFactory.create_enhanced_combat_system()
        env_system = enhanced_combat.environmental_system
        
        # Test environmental element creation
        throwable_element = env_system.create_throwable_element(
            element_id="test_barrel",
            position={"x": 10.0, "y": 10.0, "z": 0.0},
            damage=50.0,
            max_throw_distance=15.0
        )
        
        assert throwable_element.element_id == "test_barrel"
        assert throwable_element.damage == 50.0
        
        # Test area damage processing
        affected_elements = env_system.process_area_damage(
            {"x": 10.0, "y": 10.0, "z": 0.0},
            100.0,
            DamageType.PHYSICAL,
            5.0,
            "test_source"
        )
        
        assert len(affected_elements) > 0
        
    def test_tactical_positioning_integration(self):
        """Test tactical positioning system."""
        enhanced_combat = CombatMechanicsFactory.create_enhanced_combat_system()
        positioning_system = enhanced_combat.positioning_system
        
        # Create test participants
        attacker = self.factory.create_godzilla(level=5)
        target = self.factory.create_kong(level=5)
        
        # Set positions for advantage testing
        attacker_pos = Position(x=10.0, y=10.0, z=5.0)  # High ground
        target_pos = Position(x=15.0, y=15.0, z=0.0)    # Low ground
        
        positioning_system.set_participant_position(attacker, attacker_pos, "test_zone")
        positioning_system.set_participant_position(target, target_pos, "test_zone")
        
        # Calculate positioning bonuses
        bonuses = positioning_system.calculate_positioning_bonuses(
            attacker, target, "test_zone"
        )
        
        # Should have high ground advantage
        assert bonuses.get("position_advantages", [])
        assert bonuses.get("damage_multiplier", 1.0) > 1.0
```

---

## 📊 Performance Benchmark Specifications

### Test Class: `TestPerformanceBenchmarks`

```python
class TestPerformanceBenchmarks(unittest.TestCase):
    """Performance validation tests."""
    
    def test_character_creation_performance(self):
        """Benchmark character creation times."""
        factory = KaijuFactory()
        creation_times = []
        
        # Test character creation performance
        for _ in range(100):
            start_time = time.perf_counter()
            
            godzilla = factory.create_godzilla(level=1)
            kong = factory.create_kong(level=1)
            suko = factory.create_suko(level=1)
            
            end_time = time.perf_counter()
            creation_times.append(end_time - start_time)
        
        # Validate performance targets
        avg_creation_time = sum(creation_times) / len(creation_times)
        max_creation_time = max(creation_times)
        
        assert avg_creation_time < 0.01  # < 10ms average
        assert max_creation_time < 0.05  # < 50ms maximum
        
    def test_ability_execution_performance(self):
        """Benchmark ability execution times."""
        characters = [
            self.factory.create_godzilla(level=10),
            self.factory.create_kong(level=10),
            self.factory.create_suko(level=10)
        ]
        
        execution_times = {}
        
        for character in characters:
            for ability_name in character.get_signature_abilities():
                ability = character.get_ability(ability_name)
                
                # Benchmark ability execution
                start_time = time.perf_counter()
                ability.use()
                end_time = time.perf_counter()
                
                execution_time = (end_time - start_time) * 1000  # Convert to ms
                execution_times[f"{character.name}_{ability_name}"] = execution_time
                
                # Validate performance target
                assert execution_time < 1.0  # < 1ms per ability
        
        # Log performance results
        for ability, exec_time in execution_times.items():
            print(f"{ability}: {exec_time:.3f}ms")
            
    def test_combat_system_performance(self):
        """Benchmark enhanced combat system performance."""
        enhanced_combat = CombatMechanicsFactory.create_enhanced_combat_system()
        
        # Create test scenario with multiple participants
        participants = []
        for i in range(6):  # 6 characters for stress test
            char_type = i % 3
            if char_type == 0:
                participants.append(self.factory.create_godzilla(level=5))
            elif char_type == 1:
                participants.append(self.factory.create_kong(level=5))
            else:
                participants.append(self.factory.create_suko(level=5))
        
        # Benchmark combat operations
        start_time = time.time()
        combat_id = enhanced_combat.start_combat(participants)
        
        # Submit multiple actions
        for i in range(50):
            actor = participants[i % len(participants)]
            action = CombatAction(
                action_id=f"perf_test_{i}",
                actor_id=actor.combat_id,
                action_type=ActionType.ATTACK,
                target_ids=[participants[(i+1) % len(participants)].combat_id]
            )
            enhanced_combat.submit_action(combat_id, action)
        
        enhanced_combat.end_combat(combat_id)
        end_time = time.time()
        
        total_time = end_time - start_time
        assert total_time < 2.0  # Should complete in under 2 seconds
        
        # Validate turn processing time
        avg_action_time = total_time / 50
        assert avg_action_time < 0.05  # < 50ms per action
        
    def test_memory_usage_monitoring(self):
        """Monitor memory usage during operations."""
        import psutil
        import os
        
        process = psutil.Process(os.getpid())
        
        # Baseline memory
        baseline_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        # Create many characters
        characters = []
        for _ in range(100):
            characters.extend([
                self.factory.create_godzilla(),
                self.factory.create_kong(),
                self.factory.create_suko()
            ])
        
        # Check memory after character creation
        after_creation_memory = process.memory_info().rss / 1024 / 1024
        character_memory_usage = after_creation_memory - baseline_memory
        
        # Validate memory usage targets
        assert character_memory_usage < 500  # < 500MB for 300 characters
        assert character_memory_usage / 300 < 2  # < 2MB per character
        
        # Test ability usage memory
        for character in characters[:10]:  # Test subset for performance
            for ability_name in character.get_signature_abilities():
                character.use_ability(ability_name)
        
        final_memory = process.memory_info().rss / 1024 / 1024
        ability_memory_overhead = final_memory - after_creation_memory
        
        # Should not leak significant memory
        assert ability_memory_overhead < 50  # < 50MB overhead
```

---

## 🎯 Balance Validation Test Specifications

### Test Class: `TestCharacterBalance`

```python
class TestCharacterBalance(unittest.TestCase):
    """Character balance validation tests."""
    
    def test_dps_balance_validation(self):
        """Test damage per second balance across characters."""
        # Create level 10 characters for balanced comparison
        godzilla = self.factory.create_godzilla(level=10)
        kong = self.factory.create_kong(level=10)
        suko = self.factory.create_suko(level=10)
        
        characters = [godzilla, kong, suko]
        dps_values = {}
        
        for character in characters:
            total_damage = 0
            total_time = 0
            
            # Calculate theoretical DPS based on abilities
            for ability_name in character.get_signature_abilities():
                ability = character.get_ability(ability_name)
                if ability.metadata.damage > 0:  # Only damage abilities
                    damage = ability.metadata.damage
                    cooldown = ability.metadata.cooldown
                    
                    # Calculate DPS (damage per cooldown period)
                    ability_dps = damage / max(cooldown, 1.0)
                    total_damage += damage
                    total_time += cooldown
            
            # Average DPS across all abilities
            character_dps = total_damage / max(total_time, 1.0)
            dps_values[character.name] = character_dps
        
        # Validate DPS balance (within 15% variance)
        dps_list = list(dps_values.values())
        min_dps = min(dps_list)
        max_dps = max(dps_list)
        dps_variance = (max_dps - min_dps) / min_dps
        
        assert dps_variance <= 0.15  # Within 15% variance
        
        # Role-specific validation
        assert dps_values["Godzilla"] >= dps_values["Kong"]  # Tank should have good DPS
        assert dps_values["Suko"] >= min_dps  # Speed character should be competitive
        
    def test_survivability_balance(self):
        """Test survivability balance across roles."""
        godzilla = self.factory.create_godzilla(level=10)
        kong = self.factory.create_kong(level=10)
        suko = self.factory.create_suko(level=10)
        
        # Test health pools (role-appropriate)
        assert godzilla.stats.max_health > kong.stats.max_health  # Tank has most health
        assert kong.stats.max_health > suko.stats.max_health    # Agile has medium health
        
        # Test health scaling
        godzilla_health_ratio = godzilla.stats.max_health / 800.0  # Base health
        kong_health_ratio = kong.stats.max_health / 650.0
        suko_health_ratio = suko.stats.max_health / 450.0
        
        # Should scale similarly by level
        health_ratios = [godzilla_health_ratio, kong_health_ratio, suko_health_ratio]
        assert max(health_ratios) - min