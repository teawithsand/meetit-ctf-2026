const express = require('express');
const bodyParser = require('body-parser');
const path = require('path');
const { hash } = require('./fakehash.js');

const app = express();
const PORT = Number(process.env.PORT || 80);

app.use(bodyParser.urlencoded({ extended: true }));
app.use(bodyParser.json());
app.use(express.static(path.join(__dirname)));

app.get('/', (req, res) => {
  res.sendFile(path.join(__dirname, 'index.html'));
});

app.post('/verify', (req, res) => {
  let input0;
  let input1;
  let input2;
  let input3;

  if (req.body.inputs && typeof req.body.inputs === 'string') {
    const parts = req.body.inputs.split(',').map((value) => parseInt(value.trim(), 10));
    if (parts.length !== 4) {
      return res.json({
        success: false,
        message: 'Invalid input: Must provide exactly 4 comma-separated integers'
      });
    }
    [input0, input1, input2, input3] = parts;
  } else {
    input0 = parseInt(req.body.input0, 10);
    input1 = parseInt(req.body.input1, 10);
    input2 = parseInt(req.body.input2, 10);
    input3 = parseInt(req.body.input3, 10);
  }

  if ([input0, input1, input2, input3].some(Number.isNaN)) {
    return res.json({
      success: false,
      message: 'Invalid input: All inputs must be valid integers'
    });
  }

  input0 &= 0xFFFF;
  input1 &= 0xFFFF;
  input2 &= 0xFFFF;
  input3 &= 0xFFFF;

  const flag = process.env.FLAG || 'FLAG{dev_flag}';
  const targetInputs = (process.env.INPUTS || '0,0,0,0')
    .split(',')
    .map((value) => parseInt(value.trim(), 10) & 0xFFFF);

  if (targetInputs.length !== 4 || targetInputs.some(Number.isNaN)) {
    return res.json({
      success: false,
      message: 'Server configuration error'
    });
  }

  const targetHash = hash(targetInputs[0], targetInputs[1], targetInputs[2], targetInputs[3]);
  const inputHash = hash(input0, input1, input2, input3);

  if (inputHash.every((value, index) => value === targetHash[index])) {
    return res.json({ success: true, flag, hash: inputHash });
  }

  return res.json({
    success: false,
    message: `Hash mismatch: [${inputHash.join(',')}] != [${targetHash.join(',')}]`
  });
});

app.listen(PORT, '0.0.0.0', () => {
  console.log(`Server running on port ${PORT}`);
});
