import { describe, expect, it } from 'vitest';
import {
  conditionsForCanvasChips,
  formatConditionChipLabel,
  layoutConditionChips,
} from './conditionChips';

describe('formatConditionChipLabel', () => {
  it('title-cases snake_case condition ids', () => {
    expect(formatConditionChipLabel('charmed')).toBe('Charmed');
    expect(formatConditionChipLabel('frightened')).toBe('Frightened');
  });
});

describe('conditionsForCanvasChips', () => {
  it('skips hidden and unconscious', () => {
    expect(
      conditionsForCanvasChips(['charmed', 'hidden', 'unconscious'], { isDead: false }),
    ).toEqual(['charmed']);
  });

  it('returns empty for dead creatures', () => {
    expect(conditionsForCanvasChips(['charmed'], { isDead: true })).toEqual([]);
  });
});

describe('layoutConditionChips', () => {
  it('stacks chips upward above the token', () => {
    const layouts = layoutConditionChips(100, 25, ['charmed', 'frightened'], 56, false, 0);
    expect(layouts).toHaveLength(2);
    expect(layouts[0].label).toBe('Charmed');
    expect(layouts[1].label).toBe('Frightened');
    expect(layouts[0].centerY).toBeGreaterThan(layouts[1].centerY);
  });

  it('offsets above stats block when flipped', () => {
    const below = layoutConditionChips(100, 25, ['charmed'], 56, false, 0)[0].centerY;
    const above = layoutConditionChips(100, 25, ['charmed'], 56, true, 20)[0].centerY;
    expect(above).toBeLessThan(below);
  });
});
