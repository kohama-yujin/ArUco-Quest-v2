namespace ArUcoQuest.Networking.Channel
{
    /// <summary>
    /// All channel handlers (Data, Camera, Hand, Command) implement this.
    /// MessageType corresponds to the channel label (e.g., DataChannelTypes.Data).
    /// </summary>
    public interface IChannelMessageHandler
    {
        /// <summary>Channel label this handler processes.</summary>
        string MessageType { get; }

        /// <summary>Process the raw JSON string received on the channel.</summary>
        void ProcessMessage(string json);
    }
}
