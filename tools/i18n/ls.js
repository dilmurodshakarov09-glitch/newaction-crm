const r=require('./todo.json'),[a,b]=process.argv.slice(2).map(Number);console.log(r.slice(a,b).map(x=>x.i+'|'+x.t).join('\n'))
