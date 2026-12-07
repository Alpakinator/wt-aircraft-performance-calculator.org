<div class="button-panel">
	<a id="home_img" href="/">
		<img src="/images/WTAPC_logo_384.webp" alt="WTAPC logo with Home written on top" />
	</a>
	<span id="the_title">War Thunder Aircraft Performance Calculator</span>

	<a
		id="discord_button"
		title="WTAPC's Discord Server"
		href="https://discord.gg/6F7ZRk3zJG"
		target="_blank"
		rel="noopener noreferrer"
	>
		<img id="discord_icon" src="/images/discord-mark-white.svg" alt="discord logo" />
	</a>

	<a
		id="github_button"
		title="Calculating Scripts GitHub Repository"
		href="https://github.com/Alpakinator/wt-aircraft-performance-calculator"
		target="_blank"
		rel="noopener noreferrer"
	>
		<img id="github_icon" src="/images/github-mark-white.svg" alt="github logo" />
	</a>

	<!-- "WTAPC_discord.png" -->
</div>

<style>
	.button-panel {
		display: grid;
		grid-template-rows: auto;
		grid-template-columns: auto 1fr auto auto;
		column-gap: 2rem;
		align-items: center;
		justify-content: space-between;
		/* margin-bottom: 2rem; */
		width: 100%;
	}
	#the_title {
		font-variation-settings: 'wght' 200;
		display: flex;
		justify-content: left;
		font-size: 2em;
		/* margin-bottom: 0.5rem; */
	}
	#home_img {
		position: relative;
		display: flex;
		max-height: 6rem;
		max-width: 6rem;
		aspect-ratio: 1;
		margin-right: 0.5rem;
		margin-bottom: 0.5rem;
	}
	/* #home_img:hover {
		outline: 0.1rem solid rgba(255, 0, 0, 1);
	} */
	#github_button,
	#discord_button {
		width: 3rem;
		max-height: 4rem;
		opacity: 0.9;
		aspect-ratio: 1;
		position: relative;
		display: flex;
		margin-right: 0.5rem;
		margin-bottom: 0.5rem;
	}
	#github_icon,
	#discord_icon {
		width: 100%;
		aspect-ratio: 1;
	}

	@media (max-width: 900px) and (hover: none) and (pointer: coarse) {
		.button-panel {
			grid-template-columns: 25vw minmax(0, 1fr) auto auto;
			column-gap: 0.7rem;
		}

		#home_img {
			width: 25vw;
			height: 25vw;
			max-width: 25vw;
			max-height: 25vw;
			margin-right: 0.2rem;
			margin-bottom: 0;
		}

		#the_title {
			font-size: clamp(1.5rem, 6vw, 2rem);
			line-height: 1.05;
			margin-right: 0.2rem;
		}

		#github_button,
		#discord_button {
			width: clamp(2rem, 10vw, 2.8rem);
			margin-right: 0;
			margin-bottom: 0;
		}
	}

	/* #github_text{
    font-size: 0.8rem;
    position: absolute;
    top: 5%;
    left: 50%;
    transform: translateX(-50%);
    color: rgb(205, 215, 225);
    text-decoration: none;
  } */
</style>
