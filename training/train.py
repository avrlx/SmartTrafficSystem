import os

from controllers.q_learning import QLearningController


EPISODES = 500
EPSILON_DECAY_EPISODES = int(EPISODES * 0.70)
Q_TABLE_PATH = "training/q_table.json"


def calculate_reward(waiting_vehicle_seconds):
    """Negative waiting time encourages reducing traffic delays."""
    return -waiting_vehicle_seconds


def train():
    agent = QLearningController()
    episode_rewards = []

    for episode in range(EPISODES):

        # TODO: Replace with your actual simulation constructor.
        simulation = create_simulation()

        state = simulation.get_state()
        total_reward = 0

        while not simulation.is_finished():

            action = agent.choose_next_axis(state)

            # TODO: Connect action to simulation's decision interface.
            simulation.apply_decision(action)

            simulation.run_decision_block()

            next_state = simulation.get_state()

            # TODO: Obtain waiting vehicle-seconds for this block.
            waiting_vehicle_seconds = (
                simulation.get_waiting_vehicle_seconds()
            )

            reward = calculate_reward(waiting_vehicle_seconds)

            agent.update(state, action, reward, next_state)

            total_reward += reward
            state = next_state

        progress = (episode + 1) / EPISODES
        agent.decay_epsilon(progress)

        episode_rewards.append(total_reward)

        if (episode + 1) % 10 == 0:
            print(
                f"Episode {episode + 1}/{EPISODES} | "
                f"Reward: {total_reward:.2f} | "
                f"Epsilon: {agent.epsilon:.3f}"
            )

    os.makedirs("training", exist_ok=True)
    agent.save(Q_TABLE_PATH)

    print(f"\nTraining completed. Q-table saved to {Q_TABLE_PATH}")


if __name__ == "__main__":
    train()