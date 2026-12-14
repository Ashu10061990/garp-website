// CloudFront viewer-request function (cloudfront-js-2.0), deployed by `site.sh infra` as garp-edge.
// 1. garp.co.in → https://www.garp.co.in (same path and query): www is the site's own address.
// 2. A folder address gets its index.html (S3 has no directory index; "/" is DefaultRootObject).
function handler(event) {
  var req = event.request;
  var host = req.headers.host ? req.headers.host.value.toLowerCase() : '';
  if (host === 'garp.co.in') {
    var parts = [];
    for (var k in req.querystring) {
      var q = req.querystring[k];
      var vals = q.multiValue ? q.multiValue : [q];
      for (var i = 0; i < vals.length; i++) parts.push(k + (vals[i].value === '' ? '' : '=' + vals[i].value));
    }
    return {
      statusCode: 301,
      statusDescription: 'Moved Permanently',
      headers: { location: { value: 'https://www.garp.co.in' + req.uri + (parts.length ? '?' + parts.join('&') : '') } }
    };
  }
  if (req.uri.length > 1 && req.uri.charAt(req.uri.length - 1) === '/') req.uri += 'index.html';
  return req;
}
