module.exports={async rewrites(){return [{source:'/backend/:path*',destination:(process.env.API_INTERNAL_URL||'http://127.0.0.1:8000')+'/:path*'}]}};
