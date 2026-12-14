// CloudFront viewer-request function (cloudfront-js-2.0), deployed by `site.sh infra` as garp-edge.
// 1. garp.co.in → https://www.garp.co.in (same path and query): www is the site's own address.
// 2. A page address without its final slash (/services, /people/rajesh-garg) → the same address with the slash
//    (301), so it is the one address of the page (2026-12-14, the multi-page site). An address whose last part has
//    a dot (a file such as /privacy.html or /photos/x.png) is left alone.
// 3. A folder address gets its index.html (S3 has no directory index; "/" is DefaultRootObject).
function qs(req) {
  var parts = [];
  for (var k in req.querystring) {
    var q = req.querystring[k];
    var vals = q.multiValue ? q.multiValue : [q];
    for (var i = 0; i < vals.length; i++) parts.push(k + (vals[i].value === '' ? '' : '=' + vals[i].value));
  }
  return parts.length ? '?' + parts.join('&') : '';
}
function moved(location) {
  return { statusCode: 301, statusDescription: 'Moved Permanently', headers: { location: { value: location } } };
}
function handler(event) {
  var req = event.request;
  var host = req.headers.host ? req.headers.host.value.toLowerCase() : '';
  if (host === 'garp.co.in') return moved('https://www.garp.co.in' + req.uri + qs(req));
  var uri = req.uri;
  var last = uri.substring(uri.lastIndexOf('/') + 1);
  if (uri.length > 1 && last !== '' && last.indexOf('.') < 0) return moved(uri + '/' + qs(req));
  if (uri.charAt(uri.length - 1) === '/' && uri.length > 1) req.uri = uri + 'index.html';
  return req;
}
