/**
 * 江西文脉智能体 — 形象组件 v2
 *
 * 新版形象：透明背景小黑猫 GIF
 * 状态：
 * - idle     呼吸/待机动画
 * - thinking 思考倾斜
 * - talking  说话跳动
 * - happy    高兴弹跳
 * - appear   入场
 */

class AgentAvatar {
  constructor(container, options = {}) {
    this.$el = container;
    this.gifUrl = options.gifUrl || container.dataset.gif || (typeof window !== 'undefined' && window.AGENT_CAT_GIF) || 'gifs/black-cat.gif';
    this.currentState = 'idle';
    this.stateTimer = null;
    this._buildDOM();
  }

  _buildDOM() {
    this.$el.innerHTML = `<img src="${this.gifUrl}" alt="小赣" class="avatar-gif">`;
  }

  setState(state, duration = null) {
    if (this.stateTimer) {
      clearTimeout(this.stateTimer);
      this.stateTimer = null;
    }
    this._removeAllStates();
    this.$el.classList.add(`state-${state}`);
    this.currentState = state;

    if (duration && state !== 'idle') {
      this.stateTimer = setTimeout(() => this.setState('idle'), duration);
    }
    return this;
  }

  _removeAllStates() {
    ['idle', 'thinking', 'talking', 'happy', 'appear', 'disappear'].forEach(s => {
      this.$el.classList.remove(`state-${s}`);
    });
  }

  idle() { return this.setState('idle'); }
  thinking() { return this.setState('thinking'); }
  talking(duration = 2000) { return this.setState('talking', duration); }
  happy(duration = 1200) { return this.setState('happy', duration); }
  appear() { return this.setState('appear', 800); }
  disappear() { return this.setState('disappear', 500); }

  bindToChat(agentChatInstance) {
    const originalSend = agentChatInstance._sendMessage.bind(agentChatInstance);
    const avatar = this;

    agentChatInstance._sendMessage = async function () {
      const text = this.$input.value.trim();
      if (!text || this.isLoading) return;
      avatar.thinking();
      try {
        await originalSend();
        avatar.talking(2500);
      } catch (e) {
        avatar.idle();
        throw e;
      }
    };
  }

  getCurrentState() {
    return this.currentState;
  }
}

if (typeof module !== 'undefined' && module.exports) {
  module.exports = { AgentAvatar };
} else {
  window.AgentAvatar = AgentAvatar;
}
