/*
 * One of your own photos a day (tools/daily_photos.py), changing at midnight. One image is held at a time, already darkened
 * and cut to the screen; no fades. The date is looked at once a minute and when the screen comes back.
 */
(function () {
  'use strict';
  var COUNT = window.DAILY || 0, shown = -1;
  function check() {
    if (document.hidden || !COUNT) return;
    var d = new Date(), i = Math.floor(Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()) / 86400000) % COUNT;
    if (i === shown) return;
    shown = i;
    document.getElementById('wall').style.backgroundImage = 'url(icons/daily-' + i + '.jpg)';
  }
  check();
  setInterval(check, 60000);
  document.addEventListener('visibilitychange', check);
}());
