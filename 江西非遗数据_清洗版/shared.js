/**
 * shared.js — 江西文脉网站公共组件
 * 包含：导航栏 + 日历时钟（含农历/节气）+ 页脚注入
 * 
 * 使用方式：
 *   1. HTML 中引入 <script src="shared.js"></script>
 *   2. 页面 <body> 开头放一个 <div id="site-navbar"></div>
 *   3. </body> 前放一个 <div id="site-footer"></div>
 *   4. 如果需要高亮当前页，在 <body> 上加 data-nav="xxx"
 *      可选值: index, city, projects, zhijian, ar, digital, vr, jiangyou
 *   5. 可选：页面初始化时调用 Shared.onReady(fn) 注册回调
 */

var Shared = (function() {
    'use strict';

    var sharedScriptUrl = document.currentScript ? document.currentScript.src : window.location.href;

    /**
     * 按 shared.js 所在目录生成公共资源地址，避免嵌套页面按自身目录错误解析。
     * @param {string} relativePath 相对 shared.js 的资源路径。
     * @returns {string} 可直接加载的绝对资源地址。
     */
    function resolveSharedAsset(relativePath) {
        return new URL(relativePath, sharedScriptUrl).href;
    }

    // ===== 导航栏 HTML =====
    var navHTML = '<nav class="navbar" id="navbar">' +
        '<div class="logo">江西文脉</div>' +
        '<ul class="nav-links" id="navLinks">' +
        '<li><a href="index_b.html">首页</a></li>' +
        '<li><a href="city.html">城市</a></li>' +
        '<li><a href="projects.html">非遗名录</a></li>' +
        '<li><a href="zhijian.html">指尖元境</a></li>' +
        '<li><a href="ar.html">AR创意展</a></li>' +
        '<li><a href="digital.html">VR数字展馆</a></li>' +
        '<li><a href="index_b.html#screen2">江右人文</a></li>' +
        '</ul>' +
        '<div style="display:flex;align-items:center;gap:12px;">' +
        '<div class="calendar-bar" id="calendarBar">' +
        '<span class="cal-item cal-date" id="calDate"></span>' +
        '<span class="cal-sep">|</span>' +
        '<span class="cal-item cal-week" id="calWeek"></span>' +
        '<span class="cal-sep">|</span>' +
        '<span class="cal-item cal-lunar" id="calLunar"></span>' +
        '<span class="cal-sep">|</span>' +
        '<span class="cal-item cal-term" id="calTerm"></span>' +
        '<span class="cal-item cal-icon" id="calIcon"></span>' +
        '<span class="cal-sep">|</span>' +
        '<span class="cal-item cal-time" id="calTime"></span>' +
        '</div>' +
        '<div class="menu-toggle" id="menuToggle">&#9776;</div>' +
        '</div>' +
        '</nav>';

    // ===== 页脚 HTML =====
    var footerHTML = '<footer class="footer">' +
        '<div class="footer-inner">' +
        '<h3>江西文脉</h3>' +
        '<p>数据来源于江西省非物质文化遗产数字博物馆</p>' +
        '<p>https://www.jxich.cn</p>' +
        '<div class="copyright">' +
        '<p>&copy; 2026 江西文脉 - 江西省非物质文化遗产展示平台</p>' +
        '</div>' +
        '</div>' +
        '</footer>';

    // ===== 导航高亮映射 =====
    var navMap = {
        'index':    'index_b.html',
        'city':     'city.html',
        'projects': 'projects.html',
        'zhijian':  'zhijian.html',
        'ar':       'ar.html',
        'digital':  'digital.html',
        'vr':       'digital.html',
        'jiangyou': 'index_b.html#screen2'
    };

    // ===== 农历数据 =====
    var lunarInfo = [
        0x04bd8,0x04ae0,0x0a570,0x054d5,0x0d260,0x0d950,0x16554,0x056a0,0x09ad0,0x055d2,
        0x04ae0,0x0a5b6,0x0a4d0,0x0d250,0x1d255,0x0b540,0x0d6a0,0x0ada2,0x095b0,0x14977,
        0x04970,0x0a4b0,0x0b4b5,0x06a50,0x06d40,0x1ab54,0x02b60,0x09570,0x052f2,0x04970,
        0x06566,0x0d4a0,0x0ea50,0x06e95,0x05ad0,0x02b60,0x186e3,0x092e0,0x1c8d7,0x0c950,
        0x0d4a0,0x1d8a6,0x0b550,0x056a0,0x1a5b4,0x025d0,0x092d0,0x0d2b2,0x0a950,0x0b557,
        0x06ca0,0x0b550,0x15355,0x04da0,0x0a5b0,0x14573,0x052b0,0x0a9a8,0x0e950,0x06aa0,
        0x0aea6,0x0ab50,0x04b60,0x0aae4,0x0a570,0x05260,0x0f263,0x0d950,0x05b57,0x056a0,
        0x096d0,0x04dd5,0x04ad0,0x0a4d0,0x0d4d4,0x0d250,0x0d558,0x0b540,0x0b6a0,0x195a6,
        0x095b0,0x049b0,0x0a974,0x0a4b0,0x0b27a,0x06a50,0x06d40,0x0af46,0x0ab60,0x09570,
        0x04af5,0x04970,0x064b0,0x074a3,0x0ea50,0x06b58,0x055c0,0x0ab60,0x096d5,0x092e0,
        0x0c960,0x0d954,0x0d4a0,0x0da50,0x07552,0x056a0,0x0abb7,0x025d0,0x092d0,0x0cab5,
        0x0a950,0x0b4a0,0x0baa4,0x0ad50,0x055d9,0x04ba0,0x0a5b0,0x15176,0x052b0,0x0a930,
        0x07954,0x06aa0,0x0ad50,0x05b52,0x04b60,0x0a6e6,0x0a4e0,0x0d260,0x0ea65,0x0d530,
        0x05aa0,0x076a3,0x096d0,0x04afb,0x04ad0,0x0a4d0,0x1d0b6,0x0d250,0x0d520,0x0dd45,
        0x0b5a0,0x056d0,0x055b2,0x049b0,0x0a577,0x0a4b0,0x0aa50,0x1b255,0x06d20,0x0ada0
    ];
    var lunarMonthStr = ['正','二','三','四','五','六','七','八','九','十','冬','腊'];
    var lunarDayStr1 = ['初','十','廿','卅'];
    var lunarDayStr2 = ['一','二','三','四','五','六','七','八','九','十'];
    var solarTerms = ['小寒','大寒','立春','雨水','惊蛰','春分','清明','谷雨','立夏','小满','芒种','夏至','小暑','大暑','立秋','处暑','白露','秋分','寒露','霜降','立冬','小雪','大雪','冬至'];
    var solarTermsInfo = [[6,1],[20,1],[4,2],[19,2],[6,3],[21,3],[5,4],[20,4],[6,5],[21,5],[6,6],[21,6],[7,7],[23,7],[8,8],[23,8],[8,9],[23,9],[8,10],[24,10],[7,11],[22,11],[7,12],[22,12]];
    var termIcons = {'立春':'🌱','雨水':'💧','惊蛰':'🐞','春分':'🌸','清明':'🌿','谷雨':'🌾','立夏':'☀️','小满':'🌾','芒种':'🌻','夏至':'🍜','小暑':'🍉','大暑':'🔥','立秋':'🍂','处暑':'🌤️','白露':'💧','秋分':'🌙','寒露':'❄️','霜降':'🍂','立冬':'🧣','小雪':'🌨️','大雪':'⛄','冬至':'🥟','小寒':'🥶','大寒':'🧊'};

    function lYearDays(y) { var sum=348; for(var i=0x8000;i>0x8;i>>=1) sum+=(lunarInfo[y-1900]&i)?1:0; return sum+leapDays(y); }
    function leapMonth(y) { return lunarInfo[y-1900]&0xf; }
    function leapDays(y) { if(leapMonth(y)) return(lunarInfo[y-1900]&0x10000)?30:29; return 0; }
    function monthDays(y,m) { return(lunarInfo[y-1900]&(0x10000>>m))?30:29; }
    function solarToLunar(date) {
        var baseDate=new Date(1900,0,31); var offset=Math.floor((date-baseDate)/86400000); var temp=0;
        var lunarYear,lunarMonth,lunarDay,isLeap=false;
        for(lunarYear=1900;lunarYear<2101&&offset>0;lunarYear++){temp=lYearDays(lunarYear);offset-=temp;}
        if(offset<0){offset+=temp;lunarYear--;}
        for(lunarMonth=1;lunarMonth<13&&offset>0;lunarMonth++){
            if(leapMonth(lunarYear)===lunarMonth&&!isLeap){lunarMonth--;isLeap=true;temp=leapDays(lunarYear);}
            else{temp=monthDays(lunarYear,lunarMonth);}
            if(isLeap&&lunarMonth===leapMonth(lunarYear))isLeap=false;
            offset-=temp;
        }
        if(offset===0&&leapMonth(lunarYear)===lunarMonth&&!isLeap){isLeap=true;lunarMonth--;}
        if(offset<0){offset+=temp;lunarMonth--;}
        lunarDay=offset+1;
        var monthName=(isLeap?'闰':'')+lunarMonthStr[lunarMonth-1]+'月'; var dayName;
        if(lunarDay===10)dayName='初十';else if(lunarDay===20)dayName='二十';else if(lunarDay===30)dayName='三十';
        else dayName=lunarDayStr1[Math.floor((lunarDay-1)/10)]+lunarDayStr2[(lunarDay-1)%10];
        return {month:monthName,day:dayName,year:lunarYear};
    }
    function getSolarTerm(date) {
        var month=date.getMonth()+1; var day=date.getDate();
        for(var i=0;i<24;i++){var info=solarTermsInfo[i];if(info[1]===month&&Math.abs(info[0]-day)<=1){return solarTerms[i];}}
        return null;
    }
    function getWeekDay(date) { var weeks=['星期日','星期一','星期二','星期三','星期四','星期五','星期六']; return weeks[date.getDay()]; }
    function pad(n) { return n<10?'0'+n:''+n; }
    function updateCalendar() {
        var now=new Date(); var year=now.getFullYear(); var month=now.getMonth()+1; var day=now.getDate();
        var hour=now.getHours(); var min=now.getMinutes(); var sec=now.getSeconds();
        var dateStr=year+'-'+pad(month)+'-'+pad(day);
        var elD=document.getElementById('calDate'); if(elD) elD.textContent=dateStr;
        var elW=document.getElementById('calWeek'); if(elW) elW.textContent=getWeekDay(now);
        var lunar=solarToLunar(now);
        var elL=document.getElementById('calLunar'); if(elL) elL.textContent='农历'+lunar.month+lunar.day;
        var term=getSolarTerm(now);
        var termEl=document.getElementById('calTerm'); if(termEl) termEl.textContent=term||'';
        var iconEl=document.getElementById('calIcon'); if(iconEl) iconEl.textContent=term?(termIcons[term]||'📅'):'📅';
        var timeStr=pad(hour)+':'+pad(min)+':'+pad(sec);
        var elT=document.getElementById('calTime'); if(elT) elT.textContent=timeStr;
    }

    // ===== 回调队列 =====
    var _readyCallbacks = [];
    function onReady(fn) {
        if (document.readyState === 'complete' || document.readyState === 'interactive') {
            fn();
        } else {
            _readyCallbacks.push(fn);
        }
    }

    // ===== 计算路径前缀 =====
    // 根据当前页面所在目录深度，自动计算导航链接的路径前缀
    function getNavPrefix() {
        var path = window.location.pathname;
        // 去掉开头的 /
        if (path.charAt(0) === '/') path = path.substring(1);
        // 计算目录深度（有多少个 / 就有多少层）
        var parts = path.split('/');
        var depth = parts.length - 1; // 最后一个是文件名
        if (depth <= 0) return '';
        var prefix = '';
        for (var i = 0; i < depth; i++) {
            prefix += '../';
        }
        return prefix;
    }

    // ===== 注入导航栏 =====
    function injectNavbar() {
        var navSlot = document.getElementById('site-navbar');
        if (!navSlot) return;
        var prefix = getNavPrefix();
        if (prefix) {
            // 给所有导航链接加上路径前缀
            var html = navHTML.replace(/href="(?!#)([^"]+)"/g, function(match, url) {
                // 已经是绝对路径或外部链接的不处理
                if (url.indexOf('http') === 0 || url.charAt(0) === '/') return match;
                return 'href="' + prefix + url + '"';
            });
            navSlot.innerHTML = html;
        } else {
            navSlot.innerHTML = navHTML;
        }
    }

    // ===== 注入页脚 =====
    function injectFooter() {
        var footerSlot = document.getElementById('site-footer');
        if (!footerSlot) return;
        var prefix = getNavPrefix();
        if (prefix) {
            var html = footerHTML;
            // 页脚如果有链接也加前缀（目前没有，预留）
            footerSlot.innerHTML = html;
        } else {
            footerSlot.innerHTML = footerHTML;
        }
    }

    // ===== 初始化 =====
    function init() {
        // 注入导航栏
        injectNavbar();

        // 注入页脚
        injectFooter();

        // 导航栏滚动效果
        window.addEventListener('scroll', function() {
            var nb = document.getElementById('navbar');
            if (nb) {
                if (window.scrollY > 10) nb.classList.add('scrolled');
                else nb.classList.remove('scrolled');
            }
        });

        // 移动端菜单
        var mt = document.getElementById('menuToggle');
        if (mt) {
            mt.addEventListener('click', function() {
                var nl = document.getElementById('navLinks');
                if (nl) nl.classList.toggle('open');
            });
        }

        // 导航高亮
        var currentNav = document.body.getAttribute('data-nav') || '';
        if (currentNav && navMap[currentNav]) {
            var targetHref = navMap[currentNav];
            var links = document.querySelectorAll('#navLinks a');
            for (var i = 0; i < links.length; i++) {
                var href = links[i].getAttribute('href');
                // 去掉路径前缀后比较（兼容子目录页面）
                if (href === targetHref || href.endsWith(targetHref)) {
                    links[i].classList.add('active');
                    break;
                }
            }
        }

        // 日历时钟
        updateCalendar();
        setInterval(updateCalendar, 1000);

        // 注入智能体组件
        _injectAgent();

        // 触发回调
        for (var i = 0; i < _readyCallbacks.length; i++) {
            _readyCallbacks[i]();
        }
        _readyCallbacks = [];
    }

    // ===== 智能体自动注入 =====
    /**
     * 检查页面是否已经显式引入智能体组件脚本。
     * @returns {boolean} 已存在显式组件脚本时返回 true。
     */
    function hasExplicitAgentWidgetScript() {
        var scripts = document.querySelectorAll('script[src]');
        for (var i = 0; i < scripts.length; i++) {
            try {
                var scriptUrl = new URL(scripts[i].getAttribute('src'), document.baseURI);
                if (/\/agent-ui\/agent-widget\.js$/.test(scriptUrl.pathname)) return true;
            } catch (error) {
                // 无效 src 不属于可执行的智能体组件脚本，继续检查其余节点。
            }
        }
        return false;
    }

    function _injectAgent() {
        // 专题页保留显式接入时，共享层只负责导航等公共能力。
        if (document.querySelector('.agent-widget') ||
            document.getElementById('agent-widget-js') ||
            hasExplicitAgentWidgetScript()) return;

        // 注入 CSS
        var cssWidget = document.createElement('link');
        cssWidget.id = 'agent-widget-css';
        cssWidget.rel = 'stylesheet';
        cssWidget.href = resolveSharedAsset('agent-ui/agent-widget.css');

        var cssAvatar = document.createElement('link');
        cssAvatar.id = 'agent-avatar-css';
        cssAvatar.rel = 'stylesheet';
        cssAvatar.href = resolveSharedAsset('agent-ui/agent-avatar.css');

        // 注入配置
        window.AgentConfig = window.AgentConfig || {};
        window.AgentConfig.apiUrl = window.AgentConfig.apiUrl || 'http://localhost:8000';
        window.AgentConfig.welcomeMessage = window.AgentConfig.welcomeMessage || '您好！我是小赣，您的江西非遗向导。请问想了解什么？';
        window.AgentConfig.placeholder = window.AgentConfig.placeholder || '输入您想了解的内容...';
        window.AgentConfig.avatarName = window.AgentConfig.avatarName || '小赣';
        window.AgentConfig.autoInit = true;

        function loadWidget() {
            var jsWidget = document.createElement('script');
            jsWidget.id = 'agent-widget-js';
            jsWidget.src = resolveSharedAsset('agent-ui/agent-widget.js');
            document.body.appendChild(jsWidget);
        }

        function loadAgentScripts() {
            // 旧页面已内嵌形象类时只加载新版交互组件。
            if (typeof AgentAvatar !== 'undefined') {
                loadWidget();
                return;
            }
            var jsAvatar = document.createElement('script');
            jsAvatar.id = 'agent-avatar-js';
            jsAvatar.src = resolveSharedAsset('agent-ui/agent-avatar.js');
            jsAvatar.onload = loadWidget;
            document.body.appendChild(jsAvatar);
        }

        // 位置恢复依赖最终组件尺寸，必须等布局样式生效后再初始化。
        cssWidget.onload = loadAgentScripts;
        document.head.appendChild(cssWidget);
        document.head.appendChild(cssAvatar);
    }

    // DOM 就绪后执行
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }

    // 公开 API
    return {
        onReady: onReady
    };

})();
