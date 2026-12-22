/* =========================================================
   shared-nav.js — 江西文脉 · 固定导航栏（公共组件）
   注入 7 个导航链接 + 日历时钟 + 当前页高亮 + 移动端菜单
   兼容根目录页面与嵌套的「江右人文」子目录
   ========================================================= */
(function () {
    'use strict';

    // 导航项：target 为相对根目录（江西非遗数据_清洗版）的路径
    var NAV = [
        { label: '首页',     target: 'index_b.html' },
        { label: '城市',     target: 'city.html' },
        { label: '非遗名录', target: 'projects.html' },
        { label: '指尖元境', target: 'zhijian.html' },
        { label: 'AR创意展', target: 'ar.html' },
        { label: 'VR数字展馆', target: 'digital.html' },
        { label: '江右人文', target: '江右人文/index.html' }
    ];

    // 当前页面相对「文档根」的路径（如 index_b.html / 江右人文/index.html）
    // 站点通常以「江西非遗数据_清洗版」目录本身作为文档根部署（如 http://localhost:8080/江右人文/index.html），
    // 此时 URL 中并不含该目录名；两种情况统一取「目录名（若存在）之后」的部分作为相对路径。
    function pageRel() {
        var p = decodeURIComponent(window.location.pathname);
        var segs = p.split('/').filter(Boolean);
        var idx = -1;
        for (var i = 0; i < segs.length; i++) {
            if (segs[i].indexOf('江西非遗数据_清洗版') >= 0) { idx = i; break; }
        }
        var rel = (idx < 0 ? segs : segs.slice(idx + 1)).join('/');
        // 根路径（/ 或 首页重定向页 /index.html）统一视为 index_b.html
        if (!rel || rel === 'index.html') return 'index_b.html';
        return rel;
    }

    // 计算从 fromRel 到 toRel（均相对根目录）的相对路径
    function relative(fromRel, toRel) {
        var fromDir = fromRel.split('/'); fromDir.pop();
        var toParts = toRel.split('/');
        var i = 0;
        while (i < fromDir.length && i < toParts.length && fromDir[i] === toParts[i]) i++;
        var up = fromDir.length - i;
        var pre = '';
        for (var k = 0; k < up; k++) pre += '../';
        return pre + toParts.slice(i).join('/');
    }

    function buildHref(target) { return relative(pageRel(), target); }

    // ===== 农历 / 节气数据 =====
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

    function lYearDays(y){var s=348;for(var i=0x8000;i>0x8;i>>=1)s+=(lunarInfo[y-1900]&i)?1:0;return s+leapDays(y);}
    function leapMonth(y){return lunarInfo[y-1900]&0xf;}
    function leapDays(y){if(leapMonth(y))return(lunarInfo[y-1900]&0x10000)?30:29;return 0;}
    function monthDays(y,m){return(lunarInfo[y-1900]&(0x10000>>m))?30:29;}
    function solarToLunar(date){
        var baseDate=new Date(1900,0,31),offset=Math.floor((date-baseDate)/86400000),temp=0,lunarYear,lunarMonth,lunarDay,isLeap=false;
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
        var monthName=(isLeap?'闰':'')+lunarMonthStr[lunarMonth-1]+'月',dayName;
        if(lunarDay===10)dayName='初十';else if(lunarDay===20)dayName='二十';else if(lunarDay===30)dayName='三十';
        else dayName=lunarDayStr1[Math.floor((lunarDay-1)/10)]+lunarDayStr2[(lunarDay-1)%10];
        return {month:monthName,day:dayName,year:lunarYear};
    }
    function getSolarTerm(date){
        var m=date.getMonth()+1,d=date.getDate();
        for(var i=0;i<24;i++){var info=solarTermsInfo[i];if(info[1]===m&&Math.abs(info[0]-d)<=1)return solarTerms[i];}
        return null;
    }
    function getWeekDay(date){var w=['星期日','星期一','星期二','星期三','星期四','星期五','星期六'];return w[date.getDay()];}
    function pad(n){return n<10?'0'+n:''+n;}

    function updateCalendar(){
        var now=new Date(),y=now.getFullYear(),mo=now.getMonth()+1,d=now.getDate(),
            h=now.getHours(),mi=now.getMinutes(),se=now.getSeconds();
        var elD=document.getElementById('calDate'); if(elD) elD.textContent=y+'-'+pad(mo)+'-'+pad(d);
        var elW=document.getElementById('calWeek'); if(elW) elW.textContent=getWeekDay(now);
        var lunar=solarToLunar(now);
        var elL=document.getElementById('calLunar'); if(elL) elL.textContent='农历'+lunar.month+lunar.day;
        var term=getSolarTerm(now);
        var elT=document.getElementById('calTerm'); if(elT) elT.textContent=term||'';
        var elI=document.getElementById('calIcon'); if(elI) elI.textContent=term?(termIcons[term]||'📅'):'📅';
        var elTi=document.getElementById('calTime'); if(elTi) elTi.textContent=pad(h)+':'+pad(mi)+':'+pad(se);
    }

    // ===== 构建导航 HTML =====
    function navHTML(){
        var cur = pageRel();
        var html = '<nav class="navbar" id="navbar">'
            + '<div class="logo" onclick="location.href=\'' + buildHref('index_b.html') + '\'">江西文脉</div>'
            + '<ul class="nav-links" id="navLinks">';
        for (var i = 0; i < NAV.length; i++) {
            var it = NAV[i];
            var href = buildHref(it.target);
            var active = (it.target === cur) ? ' class="active"' : '';
            html += '<li><a href="' + href + '"' + active + '>' + it.label + '</a></li>';
        }
        html += '</ul>';
        html += '<div style="display:flex;align-items:center;gap:12px;">'
            + '<div class="calendar-bar" id="calendarBar">'
            + '<span class="cal-item cal-date" id="calDate"></span>'
            + '<span class="cal-sep">|</span>'
            + '<span class="cal-item cal-week" id="calWeek"></span>'
            + '<span class="cal-sep">|</span>'
            + '<span class="cal-item cal-lunar" id="calLunar"></span>'
            + '<span class="cal-sep">|</span>'
            + '<span class="cal-item cal-term" id="calTerm"></span>'
            + '<span class="cal-item cal-icon" id="calIcon"></span>'
            + '<span class="cal-sep">|</span>'
            + '<span class="cal-item cal-time" id="calTime"></span>'
            + '</div>'
            + '<div class="menu-toggle" id="menuToggle">&#9776;</div>'
            + '</div></nav>';
        return html;
    }

    function init(){
        var slot = document.getElementById('site-navbar');
        if (slot) slot.innerHTML = navHTML();

        window.addEventListener('scroll', function(){
            var nb = document.getElementById('navbar');
            if (nb) { if (window.scrollY > 10) nb.classList.add('scrolled'); else nb.classList.remove('scrolled'); }
        });

        var mt = document.getElementById('menuToggle');
        if (mt) {
            mt.addEventListener('click', function(){
                var nl = document.getElementById('navLinks');
                if (nl) nl.classList.toggle('open');
            });
        }

        updateCalendar();
        setInterval(updateCalendar, 1000);
    }

    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
    else init();
})();
