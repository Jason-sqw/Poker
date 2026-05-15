import random
from collections import Counter
from itertools import combinations
from typing import List, Tuple, Optional

class PokerEquityCalculator:
    """德州扑克胜率计算器（支持翻前/翻后）"""
    
    SUITS = [1, 2, 3, 4]
    RANKS = list(range(2, 15))
    
    def __init__(self, num_simulations: int = 50000):
        self.num_simulations = num_simulations
    
    def create_deck(self) -> List[Tuple[int, int]]:
        """创建一副牌"""
        return [(rank, suit) for rank in self.RANKS for suit in self.SUITS]
    
    def hand_rank(self, cards: List[Tuple[int, int]]) -> int:
        """5张牌评分"""
        ranks = sorted([c[0] for c in cards], reverse=True)
        suits = [c[1] for c in cards]
        
        is_flush = any(suits.count(s) >= 5 for s in set(suits))
        
        unique_ranks = sorted(set(ranks), reverse=True)
        is_straight = False
        straight_high = 0
        
        for i in range(len(unique_ranks) - 4):
            if unique_ranks[i] - unique_ranks[i+4] == 4:
                is_straight = True
                straight_high = unique_ranks[i]
                break
        
        if not is_straight and set([14, 2, 3, 4, 5]).issubset(unique_ranks):
            is_straight = True
            straight_high = 5
        
        rank_counts = Counter(ranks)
        sorted_counts = sorted(rank_counts.items(), key=lambda x: (x[1], x[0]), reverse=True)
        
        if is_flush and is_straight:
            return 9_000_000 + straight_high
        if sorted_counts[0][1] == 4:
            return 8_000_000 + sorted_counts[0][0] * 100 + sorted_counts[1][0]
        if sorted_counts[0][1] == 3 and sorted_counts[1][1] >= 2:
            return 7_000_000 + sorted_counts[0][0] * 100 + sorted_counts[1][0]
        if is_flush:
            flush_ranks = [r for r, s in cards if s == max(set(suits), key=suits.count)]
            flush_ranks.sort(reverse=True)
            score = 6_000_000
            for i, r in enumerate(flush_ranks[:5]):
                score += r * (100 ** (4-i))
            return score
        if is_straight:
            return 5_000_000 + straight_high
        if sorted_counts[0][1] == 3:
            kickers = [r for r, c in sorted_counts if r != sorted_counts[0][0]][:2]
            return 4_000_000 + sorted_counts[0][0] * 10000 + kickers[0] * 100 + kickers[1]
        if sorted_counts[0][1] == 2 and sorted_counts[1][1] == 2:
            pairs = sorted([sorted_counts[0][0], sorted_counts[1][0]], reverse=True)
            kicker = sorted_counts[2][0]
            return 3_000_000 + pairs[0] * 10000 + pairs[1] * 100 + kicker
        if sorted_counts[0][1] == 2:
            pair_rank = sorted_counts[0][0]
            kickers = [r for r, c in sorted_counts if r != pair_rank][:3]
            return 2_000_000 + pair_rank * 10000 + kickers[0] * 100 + kickers[1]
        return 1_000_000 + ranks[0] * 10000 + ranks[1] * 100 + ranks[2]
    
    def best_hand_from_seven(self, hand_cards: List[Tuple[int, int]], 
                             community_cards: List[Tuple[int, int]]) -> int:
        """7张牌选最优5张"""
        all_cards = hand_cards + community_cards
        best_score = 0
        for comb in combinations(all_cards, 5):
            score = self.hand_rank(list(comb))
            if score > best_score:
                best_score = score
        return best_score
    
    def get_equity(self, hand_cards: List[Tuple[int, int]], 
                   community_cards: List[Tuple[int, int]],
                   num_opponents: int = 1) -> dict:
        """计算胜率"""
        known_cards = hand_cards + community_cards
        
        wins = 0
        ties = 0
        
        for _ in range(self.num_simulations):
            deck = self.create_deck()
            for card in known_cards:
                if card in deck:
                    deck.remove(card)
            
            # 随机对手手牌
            opp_hands = []
            for _ in range(num_opponents):
                if len(deck) < 2:
                    break
                opp_hand = random.sample(deck, 2)
                opp_hands.append(opp_hand)
                for card in opp_hand:
                    deck.remove(card)
            
            # 补全公共牌
            final_community = list(community_cards)
            cards_needed = 5 - len(community_cards)
            if cards_needed > 0:
                if len(deck) < cards_needed:
                    break
                final_community.extend(random.sample(deck, cards_needed))
            
            my_score = self.best_hand_from_seven(hand_cards, final_community)
            opp_scores = [self.best_hand_from_seven(opp, final_community) for opp in opp_hands]
            max_opp_score = max(opp_scores) if opp_scores else 0
            
            if my_score > max_opp_score:
                wins += 1
            elif my_score == max_opp_score:
                ties += 1
        
        win_rate = wins / self.num_simulations
        tie_rate = ties / self.num_simulations
        
        return {
            'win_percent': win_rate * 100,
            'tie_percent': tie_rate * 100,
            'loss_percent': (1 - win_rate - tie_rate) * 100,
            'equity_percent': (win_rate + tie_rate/2) * 100
        }
    
    def parse_card(self, card_str: str) -> Tuple[int, int]:
        """解析单张牌，如 'Ah' -> (14,1)"""
        card_str = card_str.strip().upper()
        
        rank_map = {'A': 14, 'K': 13, 'Q': 12, 'J': 11, 'T': 10}
        suit_map = {'H': 1, 'D': 2, 'C': 3, 'S': 4}
        
        # 处理10
        if card_str.startswith('10'):
            rank = 10
            suit_char = card_str[2]
        else:
            rank_char = card_str[0]
            suit_char = card_str[1]
            if rank_char.isdigit():
                rank = int(rank_char)
            else:
                rank = rank_map.get(rank_char, 0)
        
        suit = suit_map.get(suit_char, 0)
        
        if rank < 2 or rank > 14 or suit == 0:
            raise ValueError(f"无效的牌: {card_str}")
        
        return (rank, suit)
    
    def hand_to_string(self, cards: List[Tuple[int, int]]) -> str:
        """手牌转字符串显示"""
        rank_map = {11: 'J', 12: 'Q', 13: 'K', 14: 'A'}
        suit_map = {1: '♥', 2: '♦', 3: '♣', 4: '♠'}
        return ' '.join([f"{rank_map.get(r, str(r))}{suit_map[s]}" for r, s in cards])
def calculate_pot_odds(pot_size: float, call_amount: float) -> float:
    """计算底池赔率（百分比）"""
    if call_amount <= 0:
        return 100.0
    return (call_amount / (pot_size + call_amount)) * 100


def make_decision(equity_percent: float, pot_size: float, call_amount: float, 
                  stack: float, is_all_in: bool = False) -> dict:
    """
    根据胜率和底池赔率做决策
    
    返回: {
        'action': 'fold/call/raise/all_in',
        'reason': 决策理由,
        'ev': 期望收益
    }
    """
    pot_odds = calculate_pot_odds(pot_size, call_amount)
    
    # 计算期望收益 EV = 胜率 × 赢的钱 - 败率 × 输的钱
    win_amount = pot_size + call_amount  # 跟注后能赢的总底池
    ev = (equity_percent / 100) * win_amount - (1 - equity_percent / 100) * call_amount
    
    # 决策逻辑
    if call_amount == 0:
        return {
            'action': 'check',
            'reason': '无需下注，可以过牌',
            'ev': 0,
            'pot_odds': pot_odds
        }
    
    # 全下情况
    if call_amount >= stack:
        if equity_percent > pot_odds:
            return {
                'action': 'call_all_in',
                'reason': f'胜率{equity_percent:.1f}% > 底池赔率{pot_odds:.1f}%，全下有利可图',
                'ev': ev,
                'pot_odds': pot_odds
            }
        else:
            return {
                'action': 'fold',
                'reason': f'胜率{equity_percent:.1f}% < 底池赔率{pot_odds:.1f}%，弃牌更优',
                'ev': ev,
                'pot_odds': pot_odds
            }
    
    # 常规决策
    if equity_percent > pot_odds + 10:  # 胜率远高于赔率
        return {
            'action': 'raise',
            'reason': f'胜率{equity_percent:.1f}% 远高于底池赔率{pot_odds:.1f}%，可以加注获取价值',
            'ev': ev,
            'pot_odds': pot_odds
        }
    elif equity_percent > pot_odds:  # 胜率略高于赔率
        return {
            'action': 'call',
            'reason': f'胜率{equity_percent:.1f}% > 底池赔率{pot_odds:.1f}%，跟注有正期望',
            'ev': ev,
            'pot_odds': pot_odds
        }
    elif equity_percent > pot_odds - 10:  # 胜率略低于赔率
        return {
            'action': 'call',
            'reason': f'胜率{equity_percent:.1f}% 接近底池赔率{pot_odds:.1f}%，可考虑跟注或弃牌',
            'ev': ev,
            'pot_odds': pot_odds
        }
    else:
        return {
            'action': 'fold',
            'reason': f'胜率{equity_percent:.1f}% < 底池赔率{pot_odds:.1f}%，弃牌是正确选择',
            'ev': ev,
            'pot_odds': pot_odds
        }

# ============ 交互式主程序 ============
def main():
    print("\n" + "="*60)
    print("       德州扑克胜率分析器 - 分步分析模式")
    print("="*60)
    
    calc = PokerEquityCalculator(num_simulations=50000)
    
    # ========== 第一步：输入手牌 ==========
def main():
    print("\n" + "="*60)
    print("  德州扑克胜率分析器 - 动态人数模式")
    print("="*60)
    
    calc = PokerEquityCalculator(num_simulations=50000)
    
    # ========== 第一步：输入手牌 ==========
    print("\n【第一步】请输入你的手牌")
    print("格式: Ah Kd  (A红桃, K方块)")
    print("花色: h=♥, d=♦, c=♣, s=♠")
    print("点数: A, K, Q, J, T(10), 2-9")
    
    while True:
        hand_input = input("\n你的手牌: ").strip().upper()
        try:
            cards = hand_input.split()
            if len(cards) != 2:
                print("请输入2张牌，用空格分开")
                continue
            hand = [calc.parse_card(cards[0]), calc.parse_card(cards[1])]
            if hand[0] == hand[1]:
                print("不能输入两张相同的牌")
                continue
            print(f"\n✓ 手牌: {calc.hand_to_string(hand)}")
            break
        except ValueError as e:
            print(f"✗ 输入错误: {e}")
    
    # ========== 第二步：输入筹码量 ==========
    print("\n【第二步】请输入你的筹码量")
    while True:
        try:
            stack_input = input("你的总筹码 (BB单位，如100表示100个大盲): ").strip()
            stack = float(stack_input)
            if stack <= 0:
                print("筹码量必须大于0")
                continue
            print(f"\n✓ 筹码: {stack} BB")
            break
        except ValueError:
            print("请输入数字")
    
    
    calc.num_simulations = 10000
    
    # ========== 翻牌前：输入初始对手人数 ==========
    print("\n" + "="*60)
    print("【翻牌前 Preflop】")
    print("说明：当前还有多少对手没有弃牌？")
    
    print("  - 如果你是第一个行动，则输入当前桌上总人数（包括你自己）-1")

    
    while True:
        try:
            opp_input = input("\n当前对手人数 (1-8): ").strip()
            num_opponents = int(opp_input)
            if num_opponents < 1 or num_opponents > 8:
                print("对手人数应在1-8之间")
                continue
            print(f"\n✓ 翻牌前将对抗 {num_opponents} 个对手")
            break
        except ValueError:
            print("请输入数字")
    

    # 输入底池和当前下注
    print("\n【当前下注情况】")
    while True:
        try:
            pot_input = input("当前底池大小 (BB): ").strip()
            pot_size = float(pot_input)
            if pot_size < 0:
                print("底池不能为负数")
                continue
            break
        except ValueError:
            print("请输入数字")
    
    while True:
        try:
            call_input = input("你需要跟注的金额 (BB，0表示无需跟注): ").strip()
            call_amount = float(call_input)
            if call_amount < 0:
                print("跟注金额不能为负数")
                continue
            if call_amount > stack:
                print(f"警告：跟注金额({call_amount}BB)超过你的筹码({stack}BB)，将视为全下")
            break
        except ValueError:
            print("请输入数字")
    
    # 计算翻前胜率
    print("\n正在计算翻前胜率...")
    result = calc.get_equity(hand, [], num_opponents)
    
    print(f"\n【翻牌前 - 分析结果】")
    print(f"手牌: {calc.hand_to_string(hand)}")
    print(f"对手: {num_opponents}人")
    print(f"底池: {pot_size} BB")
    print(f"需跟注: {call_amount} BB")
    print(f"你的筹码: {stack} BB")
    print("-"*40)
    print(f"胜率:   {result['win_percent']:.2f}%")
    print(f"权益:   {result['equity_percent']:.2f}%")
    
    # 决策建议
    decision = make_decision(result['equity_percent'], pot_size, call_amount, stack)
    print(f"\n【决策建议】")
    print(f"底池赔率: {decision['pot_odds']:.1f}%")
    print(f"期望收益: {decision['ev']:.2f} BB")
    print(f"建议: {decision['action'].upper()}")
    print(f"理由: {decision['reason']}")
    
    # ========== 后续阶段 ==========
    print("\n" + "="*60)
    print("【后续阶段】每张公共牌发出后，更新胜率和决策")
    community_cards = []
    stage = 0
    last_stack = stack
    
    while stage < 3:
        print(f"\n{'='*60}")
        if stage == 0:
            print("【翻牌 Flop】- 发3张公共牌")
            prompt_cards = "请输入翻牌 3张牌 (如: 2h 7h Qd): "
            expected_count = 3
        elif stage == 1:
            print("【转牌 Turn】- 发1张公共牌")
            prompt_cards = "请输入转牌 1张牌 (如: 3c): "
            expected_count = 1
        else:
            print("【河牌 River】- 发1张公共牌")
            prompt_cards = "请输入河牌 1张牌 (如: Js): "
            expected_count = 1
        
        # 输入公共牌
        while True:
            user_input = input(prompt_cards).strip().upper()
            if user_input == 'Q':
                print("\n分析结束，再见！")
                return
            elif user_input == 'S':
                print("\n跳过后续分析")
                break
            
            try:
                cards = user_input.split()
                if len(cards) != expected_count:
                    print(f"✗ 需要输入 {expected_count} 张牌")
                    continue
                
                new_cards = [calc.parse_card(c) for c in cards]
                all_used = hand + community_cards
                duplicate = False
                for card in new_cards:
                    if card in all_used:
                        print(f"✗ 牌已被使用")
                        duplicate = True
                        break
                
                if not duplicate:
                    community_cards.extend(new_cards)
                    print(f"\n✓ 公共牌: {calc.hand_to_string(community_cards)}")
                    break
            except ValueError as e:
                print(f"✗ 输入错误: {e}")
        
        # 更新对手人数
        stage_name = ["Flop", "Turn", "River"][stage]
        print(f"\n【{stage_name} - 更新信息】")
        
        while True:
            try:
                new_opponents = input(f"当前剩余对手人数 (0-{num_opponents}): ").strip()
                new_opponents = int(new_opponents)
                if new_opponents < 0 or new_opponents > num_opponents:
                    print(f"人数应在0-{num_opponents}之间")
                    continue
                if new_opponents == 0:
                    print("\n🎉 没有对手了！你已赢得底池！")
                    return
                num_opponents = new_opponents
                break
            except ValueError:
                print("请输入数字")
        
        # 更新底池和下注信息
        print("\n【当前下注情况】")
        while True:
            try:
                new_pot = input(f"当前底池大小 (BB，原{pot_size}): ").strip()
                if new_pot == "":
                    new_pot = pot_size
                else:
                    new_pot = float(new_pot)
                
                new_call = input(f"你需要跟注的金额 (BB，原{call_amount}): ").strip()
                if new_call == "":
                    new_call = call_amount
                else:
                    new_call = float(new_call)
                
                if new_call > last_stack:
                    print(f"警告：跟注金额超过剩余筹码({last_stack}BB)")
                
                pot_size = new_pot
                call_amount = new_call
                break
            except ValueError:
                print("请输入数字")
        
        # 计算当前胜率
        print("\n正在计算当前胜率...")
        result = calc.get_equity(hand, community_cards, num_opponents)
        
        print(f"\n【{stage_name} - 分析结果】")
        print(f"公共牌: {calc.hand_to_string(community_cards)}")
        print(f"对手: {num_opponents}人")
        print(f"底池: {pot_size} BB")
        print(f"需跟注: {call_amount} BB")
        print(f"剩余筹码: {last_stack - call_amount:.1f} BB")
        print("-"*40)
        print(f"胜率:   {result['win_percent']:.2f}%")
        print(f"权益:   {result['equity_percent']:.2f}%")
        
        # 决策建议
        decision = make_decision(result['equity_percent'], pot_size, call_amount, last_stack)
        print(f"\n【决策建议】")
        print(f"底池赔率: {decision['pot_odds']:.1f}%")
        print(f"期望收益: {decision['ev']:.2f} BB")
        print(f"建议: {decision['action'].upper()}")
        print(f"理由: {decision['reason']}")
        
        # 如果建议弃牌，询问是否继续分析
        if decision['action'] == 'fold' and stage < 2:
            print("\n⚠️  系统建议弃牌，是否继续分析后续牌局？(y/n)")
            if input().strip().lower() != 'y':
                print("分析结束")
                return
        
        # 更新筹码
        if decision['action'] in ['call', 'raise', 'call_all_in']:
            last_stack -= call_amount
        
        stage += 1
    
    print("\n" + "="*60)
    print("感谢使用！")
    print("="*60)


if __name__ == "__main__":
    main()

    
   