function Register() {
  return (
    <div className="min-h-screen bg-zinc-950 flex items-center justify-center px-4">

      <div className="w-full max-w-md bg-zinc-900 p-8 rounded-2xl border border-zinc-800">

        <h1 className="text-3xl font-bold text-blue-500 text-center">
          FaceAI
        </h1>

        <h2 className="text-2xl font-semibold text-white text-center mt-6">
          Create Account
        </h2>

        <p className="text-zinc-400 text-center mt-2">
          Register to get started
        </p>

        <form className="mt-8">

          <label className="text-zinc-300 block mb-2">
            Full Name
          </label>
          <input
            type="text"
            placeholder="Enter your name"
            className="w-full p-3 rounded-lg bg-zinc-800 border border-zinc-700 text-white outline-none focus:border-blue-500"
          />

          <label className="text-zinc-300 block mt-5 mb-2">
            Email Address
          </label>
          <input
            type="email"
            placeholder="Enter your email"
            className="w-full p-3 rounded-lg bg-zinc-800 border border-zinc-700 text-white outline-none focus:border-blue-500"
          />

          <label className="text-zinc-300 block mt-5 mb-2">
            Password
          </label>
          <input
            type="password"
            placeholder="Create a password"
            className="w-full p-3 rounded-lg bg-zinc-800 border border-zinc-700 text-white outline-none focus:border-blue-500"
          />

          <button
            type="button"
            className="w-full mt-7 bg-blue-600 hover:bg-blue-700 text-white font-semibold py-3 rounded-lg"
          >
            Create Account
          </button>

        </form>

        <p className="text-zinc-400 text-center mt-6">
          Already have an account?
          <span className="text-blue-400 ml-2 cursor-pointer">
            Login
          </span>
        </p>

      </div>

    </div>
  );
}

export default Register;