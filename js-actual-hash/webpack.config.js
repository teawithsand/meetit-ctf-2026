const path = require('path');

module.exports = {
  mode: 'production',
  entry: path.resolve(__dirname, 'src/client/loophash.js'),
  output: {
    path: path.resolve(__dirname, 'src/server/static'),
    filename: 'loophash.js',
    iife: true
  },
  optimization: {
    minimize: true,
    mangleExports: 'size'
  }
};