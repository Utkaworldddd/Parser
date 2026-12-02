var pickerBridge = null;
var pickerActive = false;
var pickerHover = null;
var pickerHoverOutline = "";
var pickerMarked = [];
var pickerCurrent = null;
var pickerStack = [];
var pickerLoose = false;
var pickerMode = "items";

function pickerClasses(el) {
    var counts = [];
    var best = 0;
    for (var i = 0; i < el.classList.length; i++) {
        var count = document.getElementsByClassName(el.classList[i]).length;
        counts.push(count);
        if (count > best) {
            best = count;
        }
    }
    var names = [];
    for (var i = 0; i < el.classList.length; i++) {
        if (counts[i] >= 3 || counts[i] == best) {
            names.push(el.classList[i]);
        }
    }
    return names;
}

function pickerPart(el) {
    var part = el.tagName.toLowerCase();
    var names = pickerClasses(el);
    for (var i = 0; i < names.length; i++) {
        part = part + "." + CSS.escape(names[i]);
    }
    return part;
}

function pickerLooseSelector(el) {
    var tag = el.tagName.toLowerCase();
    var names = pickerClasses(el);
    if (names.length == 0) {
        return pickerSelector(el);
    }
    var counts = [];
    var best = 0;
    for (var i = 0; i < names.length; i++) {
        var count = document.querySelectorAll(tag + "." + CSS.escape(names[i])).length;
        counts.push(count);
        if (count > best) {
            best = count;
        }
    }
    var selector = tag;
    for (var i = 0; i < names.length; i++) {
        if (counts[i] == best) {
            selector = selector + "." + CSS.escape(names[i]);
        }
    }
    return selector;
}

function pickerSelector(el) {
    var parts = [];
    var cur = el;
    while (cur && cur.tagName && parts.length < 6) {
        if (parts.length >= 2 && parts.join("").indexOf(".") != -1) {
            break;
        }
        var tag = cur.tagName.toLowerCase();
        if (tag == "body" || tag == "html") {
            break;
        }
        parts.unshift(pickerPart(cur));
        cur = cur.parentElement;
    }
    var selector = parts.join(" > ");
    while (parts.length > 1 && document.querySelectorAll(selector).length < 2) {
        parts.shift();
        selector = parts.join(" > ");
    }
    return selector;
}

function pickerItems(selector) {
    var found = document.querySelectorAll(selector);
    var items = [];
    for (var i = 0; i < found.length; i++) {
        var el = found[i];
        var tag = el.tagName.toLowerCase();
        var value = el.innerText ? el.innerText.trim() : "";
        var link = "";
        if (tag == "a") {
            link = el.href;
        }
        if (tag == "img") {
            link = el.src;
            value = el.alt;
        }
        if (value == "" && link == "") {
            continue;
        }
        items.push({ value: value, link: link });
    }
    return items;
}

function pickerCollect(selector) {
    return JSON.stringify(pickerItems(selector));
}

function pickerClearHover() {
    if (pickerHover) {
        pickerHover.style.outline = pickerHoverOutline;
        pickerHover = null;
    }
}

function pickerClearMarked() {
    for (var i = 0; i < pickerMarked.length; i++) {
        pickerMarked[i][0].style.outline = pickerMarked[i][1];
    }
    pickerMarked = [];
}

function pickerMark(selector) {
    pickerClearMarked();
    var found = document.querySelectorAll(selector);
    for (var i = 0; i < found.length; i++) {
        pickerMarked.push([found[i], found[i].style.outline]);
        found[i].style.outline = "2px solid #2e9e4f";
    }
}

function pickerApply(el) {
    pickerCurrent = el;
    var strict = pickerSelector(el);
    var loose = pickerLooseSelector(el);
    var selector = strict;
    var other = loose;
    if (pickerLoose) {
        selector = loose;
        other = strict;
    }
    var items = pickerItems(selector);
    var otherCount = pickerItems(other).length;
    pickerMark(selector);
    if (pickerBridge) {
        pickerBridge.send(JSON.stringify({ selector: selector, items: items, other: otherCount }));
    }
}

function pickerSetLoose(flag) {
    pickerLoose = flag;
    if (pickerCurrent) {
        pickerApply(pickerCurrent);
    }
}

function pickerWider() {
    if (!pickerCurrent) {
        return;
    }
    var parent = pickerCurrent.parentElement;
    if (!parent) {
        return;
    }
    var tag = parent.tagName.toLowerCase();
    if (tag == "body" || tag == "html") {
        return;
    }
    pickerStack.push(pickerCurrent);
    pickerApply(parent);
}

function pickerNarrower() {
    if (pickerStack.length == 0) {
        return;
    }
    pickerApply(pickerStack.pop());
}

function pickerFullSelector(el) {
    var parts = [];
    var cur = el;
    while (cur && cur.tagName) {
        var tag = cur.tagName.toLowerCase();
        if (tag == "body" || tag == "html") {
            break;
        }
        parts.unshift(pickerPart(cur));
        cur = cur.parentElement;
    }
    return parts.join(" > ");
}

function pickerClickMore(selector) {
    var el = document.querySelector(selector);
    if (!el || el.offsetParent === null || el.disabled) {
        return -1;
    }
    el.scrollIntoView({ block: "center" });
    el.click();
    return document.body.scrollHeight;
}

function pickerStart() {
    pickerClearMarked();
    pickerMode = "items";
    pickerActive = true;
}

function pickerStartMore() {
    pickerMode = "more";
    pickerActive = true;
}

function pickerStop() {
    pickerClearHover();
    pickerActive = false;
}

document.addEventListener("mouseover", function (e) {
    if (!pickerActive) {
        return;
    }
    pickerClearHover();
    pickerHover = e.target;
    pickerHoverOutline = e.target.style.outline;
    e.target.style.outline = "2px solid #e0442e";
}, true);

document.addEventListener("mouseout", function (e) {
    if (!pickerActive) {
        return;
    }
    pickerClearHover();
}, true);

document.addEventListener("click", function (e) {
    if (!pickerActive) {
        return;
    }
    e.preventDefault();
    e.stopPropagation();
    pickerClearHover();
    pickerActive = false;
    if (pickerMode == "more") {
        if (pickerBridge) {
            pickerBridge.send(JSON.stringify({ more: pickerFullSelector(e.target) }));
        }
        return;
    }
    pickerStack = [];
    pickerApply(e.target);
}, true);

if (typeof qt != "undefined") {
    new QWebChannel(qt.webChannelTransport, function (channel) {
        pickerBridge = channel.objects.bridge;
    });
}
