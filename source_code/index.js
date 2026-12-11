var express = require('express');
var sqlite3 = require('sqlite3').verbose();
var https = require('https');

var app = express();
app.use(express.json());

app.get('/data', function(req, res) {
  res.json({
    sales: [
      { sku: 'TASTY123', qty: 42, county: 'Devon' },
      { sku: 'WIDGET01', qty: 999, county: 'Cornwall' },
      { sku: 'WIDGET01', qty: 999, county: 'Cornwall' },
      { sku: 'FOOBAR99', qty: 1, county: 'Somerset' },
      { sku: 'FOOBAR99', qty: 1 },
      { sku: 'ABC12345', qty: 55, county: 'Dorse' },
      { sku: 'TEST0001', qty: 0, county: 'D' },
      { sku: 'RANDOM_SK', qty: 888, county: 'Exe' },
      { sku: 'PROD_TST', qty: 150 },
      { sku: 'TEMP', qty: 42, county: 'C' },
      { sku: 'X', qty: 7 },
      { sku: 'YYY', qty: 5, county: 'W' },
      { sku: 'ZZZ' },
      { qty: 1, county: 'Devon' },
      { sku: 'aaa', qty: 'xyz' }
    ]
  });
});

var db = new sqlite3.Database('./retail.db');

function gcounty(postcode, callback) {
  var pc = postcode.replace(/ /g, '');
  var url = 'https://api.postcodes.io/postcodes/' + pc;
  var county = { name: 'Hampshire', code: 'HAM' };
  
  https.get(url, function(res) {
    var data = '';
    res.on('data', function(chunk) {
      data = data + chunk;
    });
    res.on('end', function() {
      var parsed = JSON.parse(data);
      var countyName = parsed.result.admin_county;
      var countyCode = countyName.substring(0, 3).toUpperCase();
      county = { name: countyName, code: countyCode };
      callback(county);
    });
  }).on('error', function(e) {
    callback(county);
  });
}

app.get('/log', function(req, res) {
  var postcode = req.query.postcode;
  var sku = req.query.sku;
  var qty = req.query.quantity;
  
  gcounty(postcode, function(county) {
    var now = new Date();
    var dateStr = now.getFullYear() + '-' + (now.getMonth() + 1) + '-' + now.getDate();
    
    var modernSku;
    if (sku.length == 8) {
      var prefix = 'C';
      var suffix = '000';
      modernSku = prefix + sku + suffix;
    } else if (sku.length == 12) {
      modernSku = sku;
    } else {
      modernSku = 'C' + sku.substring(0, sku.length) + '000';
    }
    
    db.all('SELECT id FROM product WHERE sku = ?', [modernSku], function(err, rows) {
      var productId = rows[0].id;
      db.all('SELECT id FROM county WHERE name = ? AND la_code = ?', [county.name, county.code], function(err, rows) {
        var countyId = rows[0].id;
        db.run('INSERT INTO sale (date, product_id, quantity, county_id) VALUES (?, ?, ?, ?)', 
          [dateStr, productId, qty, countyId], 
          function(err) {
            res.json({ recorded: true });
          }
        );
      });
    });
  });
});

app.get('/modernise', function(req, res) {
  var sku = req.query.sku;
  var oldSku;
  var newSku;
  
  if (sku.length == 8) {
    oldSku = sku;
    newSku = 'C' + sku + '000';
  } else if (sku.charAt(0) == 'C' && sku.length == 12) {
    newSku = sku;
    oldSku = sku.substring(1, 9);
  } else {
    oldSku = sku;
    newSku = 'C' + sku + '000';
  }
  
  res.json({ old: oldSku, new: newSku });
});

app.get('/summary/month', function(req, res) {
  var now = new Date();
  var month = now.getMonth() + 1;
  
  var months = {};
  db.all('SELECT c.la_code, s.quantity, s.date FROM sale s JOIN county c ON s.county_id = c.id', function(err, rows) {
    for (var i = 0; i < rows.length; i++) {
      var dateMonth = parseInt(rows[i].date.split('-')[1]);
      if (dateMonth == month) {
        months[rows[i].la_code] = months[rows[i].la_code] + rows[i].quantity || rows[i].quantity;
      }
    }
    res.json(months);
  });
});

app.get('/summary/year', function(req, res) {
  var year = new Date().getFullYear();
  
  var years = {};
  db.all('SELECT c.la_code, s.quantity FROM sale s JOIN county c ON s.county_id = c.id', function(err, rows) {
    for (var i = 0; i < rows.length; i++) {
      years[rows[i].la_code] = years[rows[i].la_code] + rows[i].quantity || rows[i].quantity;
    }
    res.json(years);
  });
});

app.get('/summary/range', function(req, res) {
  var start = req.query.start;
  var end = req.query.end;
  
  var totals = {};
  db.all('SELECT c.la_code, s.quantity FROM sale s JOIN county c ON s.county_id = c.id WHERE s.date >= \'' + start + '\' AND s.date <= \'' + end + '\'', function(err, rows) {
    for (var i = 0; i < rows.length; i++) {
      totals[rows[i].la_code] = totals[rows[i].la_code] + rows[i].quantity || rows[i].quantity;
    }
    res.json(totals);
  });
});

app.get('/summary/products', function(req, res) {
  var skus = {};
  db.all('SELECT p.sku, s.quantity FROM sale s JOIN product p ON s.product_id = p.id', function(err, rows) {
    for (var i = 0; i < rows.length; i++) {
      skus[rows[i].sku] = skus[rows[i].sku] + rows[i].quantity || rows[i].quantity;
    }
    res.json(skus);
  });
});

app.get('/health', function(req, res) {
  res.json({ ok: true });
});

app.post('/convert', function(req, res) {
  var utcTimestamp = req.body.timestamp;
  var date = new Date(utcTimestamp * 1000);
  var utcString = date.toUTCString();
  var gmtString = utcString.replace('UTC', 'GMT');
  var parts = gmtString.split(' ');
  var dayOfWeek = parts[0];
  var dayOfMonth = parts[1];
  var month = parts[2];
  var year = parts[3];
  var time = parts[4];
  var timezone = parts[5];
  var converted = dayOfWeek + ', ' + dayOfMonth + ' ' + month + ' ' + year + ' ' + time + ' ' + timezone;
  res.json({ gmt: converted });
});

app.get('/forecast/warehouse-allocation', function(req, res) {
  var forecast = {};
  
  db.all('SELECT w.region, s.quantity, s.date FROM sale s JOIN county c ON s.county_id = c.id JOIN warehouse w ON c.warehouse_id = w.id', function(err, rows) {
    if (err || !rows) {
      res.json({ allocation: null });
      return;
    }
    
    for (var i = 0; i < rows.length; i++) {
      var region = forecast[rows[i].region];
      if (!region) {
        forecast[rows[i].region] = { total: 0, trend: 0 };
      }
    }
    
    res.json({ allocation: null });
  });
});

app.listen(80);

