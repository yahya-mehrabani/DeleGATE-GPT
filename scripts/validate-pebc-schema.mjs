#!/usr/bin/env node
import { createRequire } from "node:module";
const require = createRequire(import.meta.url);
const fs=require("node:fs"), path=require("node:path");
const Ajv2020=require("ajv/dist/2020").default, addFormats=require("ajv-formats").default;
const root=path.resolve(path.dirname(new URL(import.meta.url).pathname),"..");
const schema=JSON.parse(fs.readFileSync(path.join(root,"schemas/pebc/v0.1.0/pebc.schema.json"),"utf8"));
const vectors=JSON.parse(fs.readFileSync(path.join(root,"schemas/pebc/v0.1.0/test-vectors.json"),"utf8"));
const ajv=new Ajv2020({allErrors:true,strict:true}); addFormats(ajv); ajv.addSchema(schema);
let ok=0; const failures=[];
for(const vector of vectors.vectors){
 const target={$schema:schema.$schema,$defs:schema.$defs,$ref:vector.target};
 const validate=ajv.compile(target), valid=validate(vector.instance), actual=valid?"valid":"invalid";
 if(actual!==vector.expect) failures.push(vector.id+": expected "+vector.expect+", got "+actual+": "+JSON.stringify(validate.errors||[]));
 else ok++;
}
console.log("Ajv 2020-12: "+ok+"/"+vectors.vectors.length+" vectors passed");
if(failures.length){console.error(failures.join("\n"));process.exit(1);}
